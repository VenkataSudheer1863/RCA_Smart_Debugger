"""
Project-based API endpoints
"""
from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List, Dict, Any
import logging
from requests.auth import HTTPBasicAuth
import requests
from jira import JIRA

from app.project_manager import project_manager
from app.github.clone import clone_repository
from app.parsers.orchestrator import parse_repository
from app.business_docs.processor import process_business_docs
from app.context_engine.builder import build_unified_context
from app.jira.processor import process_jira_tickets
from app.rca_engine.analyzer import analyze_tickets
from app.consolidation.engine import consolidate_issues
from app.test_generator.generator import generate_test_cases
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["projects"])

@router.post("/create")
async def create_project(data: Dict[str, str]):
    """Create a new project with GitHub repository and Jira integration
    
    Required fields:
    - name: Project name
    - repo_url: GitHub repository URL (for code analysis)
    - jira_project_key: Jira project key (for issue tracking)
    - description: Brief project description
    """
    try:
        name = data.get("name")
        repo_url = data.get("repo_url")
        github_token = data.get("github_token")
        jira_project_key = data.get("jira_project_key", "").upper()
        description = data.get("description")
        auto_ingest = data.get("auto_ingest", "true").lower() == "true"
        
        # Validation
        if not name:
            raise HTTPException(status_code=400, detail="Project name is required")
        
        if not repo_url:
            raise HTTPException(status_code=400, detail="GitHub repository URL is required for code analysis")
        
        if not jira_project_key:
            raise HTTPException(status_code=400, detail="Jira project key is required. Get it from your Jira project settings")
        
        # Validate GitHub URL format
        if not repo_url.startswith("https://github.com/"):
            raise HTTPException(status_code=400, detail="Invalid GitHub repository URL. Must start with https://github.com/")
        
        # Validate Jira config
        if not (settings.atlassian_base_url and settings.atlassian_api_token and settings.atlassian_email):
            raise HTTPException(status_code=400, detail="Jira integration not configured in environment variables")
        
        # Create project with Jira key
        project = project_manager.create_project(
            name, 
            repo_path=None, 
            repo_url=repo_url, 
            github_token=github_token,
            jira_project_key=jira_project_key
        )
        
        result = {
            "status": "success",
            "project": project.to_dict(),
            "message": f"Project created successfully with Jira project key: {jira_project_key}"
        }
        
        # Automatically ingest repository and sync Jira issues
        if auto_ingest:
            try:
                logger.info(f"[{name}] Starting auto-ingestion for repository: {repo_url}")
                
                # Set current project
                project_manager.set_current_project(name)
                
                # Initialize project database
                from app.database.project_db import project_db
                project_db.init_project_db(name)
                logger.info(f"[{name}] Database initialized")
                
                # Clone and parse repository
                from app.github.clone import clone_repository
                from app.parsers.orchestrator import parse_repository
                
                logger.info(f"[{name}] Cloning repository...")
                repo_path = clone_repository(repo_url, name, replace_existing=False)
                logger.info(f"[{name}] Repository cloned to: {repo_path}")
                
                logger.info(f"[{name}] Parsing repository...")
                parse_result = parse_repository(repo_path, name)
                logger.info(f"[{name}] Parsed {parse_result['total_files']} files, Languages: {parse_result.get('languages', {})}")
                
                # Build context
                logger.info(f"[{name}] Building context...")
                from app.context_engine.project_builder import build_project_context
                context_result = build_project_context(name)
                logger.info(f"[{name}] Context built with {context_result['embeddings_count']} embeddings")
                
                # Sync Jira issues
                try:
                    logger.info(f"[{name}] Syncing issues from Jira project: {jira_project_key}...")
                    jira_result = await sync_jira_internal(name, jira_project_key)
                    logger.info(f"[{name}] Synced {jira_result.get('total_issues', 0)} Jira issues")
                except Exception as e:
                    logger.warning(f"[{name}] Jira issue sync failed (continuing): {e}")
                    jira_result = {"total_issues": 0, "error": str(e)}

                # Update project
                project_manager.update_project(name, {
                    "repo_path": repo_path,
                    "code_indexed": True,
                    "context_built": True,
                    "stats": {
                        "files_parsed": parse_result["total_files"],
                        "languages": parse_result["languages"],
                        "code_blocks": context_result["code_blocks"],
                        "business_rules": context_result["business_rules"],
                        "embeddings": context_result["embeddings_count"],
                        "tickets_processed": jira_result.get("total_issues", 0)
                    }
                })
                
                logger.info(f"[{name}] Auto-ingestion completed successfully")
                
                result["auto_ingest"] = {
                    "status": "success",
                    "files_parsed": parse_result["total_files"],
                    "languages": parse_result["languages"],
                    "embeddings_generated": context_result["embeddings_count"],
                    "jira_issues_synced": jira_result.get("total_issues", 0)
                }
                
            except Exception as e:
                logger.error(f"[{name}] Auto-ingestion failed: {str(e)}", exc_info=True)
                result["auto_ingest"] = {
                    "status": "failed",
                    "error": str(e),
                    "message": "Project created but auto-ingestion failed. You can manually ingest the repository."
                }
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_projects():
    """List all projects with live stats from each project's DB"""
    try:
        from app.database.project_db import project_db
        from app.database.models import BusinessRule, Ticket

        projects = []
        for name in project_manager.list_projects():
            project = project_manager.get_project(name)
            if not project:
                continue

            project_dict = project.to_dict()

            # Enrich with live counts from the project DB
            try:
                db = project_db.get_session(name)
                try:
                    live_rules = db.query(BusinessRule).count()
                    live_tickets = db.query(Ticket).count()
                    stats = project_dict.get("stats", {}).copy()
                    stats["business_rules"] = live_rules
                    stats["tickets_processed"] = live_tickets
                    project_dict["stats"] = stats
                finally:
                    db.close()
            except Exception:
                pass  # DB not yet initialised — keep stored stats

            projects.append(project_dict)

        return {"projects": projects}
    except Exception as e:
        logger.error(f"Error listing projects: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_name}")
async def get_project(project_name: str):
    """Get project details with live stats from DB"""
    try:
        project = project_manager.get_project(project_name)
        if not project:
            raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found")
        
        project_dict = project.to_dict()
        
        # Enrich stats with live counts from the project DB
        try:
            from app.database.project_db import project_db
            from app.database.models import BusinessRule, Ticket
            db = project_db.get_session(project_name)
            try:
                live_rules = db.query(BusinessRule).count()
                live_tickets = db.query(Ticket).count()
                stats = project_dict.get("stats", {}).copy()
                stats["business_rules"] = live_rules
                stats["tickets_processed"] = live_tickets
                project_dict["stats"] = stats
            finally:
                db.close()
        except Exception:
            pass  # If DB not yet initialised, return stored stats as-is
        
        return {"project": project_dict}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/ingest/github")
async def ingest_github(project_name: str, data: Dict[str, str]):
    """Ingest GitHub repository for a project
    
    When a new repo is provided, it replaces the old code context while preserving
    business documents and Jira tickets.
    """
    try:
        # Set current project
        project_manager.set_current_project(project_name)
        
        # Initialize project database
        from app.database.project_db import project_db
        project_db.init_project_db(project_name)
        
        repo_url_or_path = data.get("repo_url_or_path")
        if not repo_url_or_path:
            raise HTTPException(status_code=400, detail="repo_url_or_path is required")
        
        logger.info(f"[{project_name}] Ingesting repository: {repo_url_or_path}")
        
        # Check if project already has code indexed
        project = project_manager.get_project(project_name)
        if project and project.code_indexed:
            logger.info(f"[{project_name}] Replacing existing code context with new repository")
            
            # Clear old code metadata and dependency graph
            project_db.clear_code_metadata(project_name)
            
            # Clear code vector store
            from app.vector_store.project_faiss import clear_project_code_context
            from app.embeddings.generator import embedding_generator
            clear_project_code_context(project_name, embedding_generator.dimension)
        
        # Clone new repository (with cleanup of old cloned repos)
        repo_path = clone_repository(repo_url_or_path, project_name, replace_existing=True)
        
        logger.info(f"[{project_name}] Parsing repository")
        from app.parsers.orchestrator import parse_repository
        parse_result = parse_repository(repo_path, project_name)
        
        # Update project with repo_url if it's a GitHub URL
        update_data = {
            "repo_path": repo_path,
            "code_indexed": True,
            "stats": {
                "files_parsed": parse_result["total_files"],
                "languages": parse_result["languages"]
            }
        }
        
        # If repo_url is provided and it's a GitHub URL, update it
        if repo_url_or_path.startswith("https://github.com/"):
            update_data["repo_url"] = repo_url_or_path
        
        project_manager.update_project(project_name, update_data)
        
        return {
            "status": "success",
            "repo_path": repo_path,
            "files_parsed": parse_result["total_files"],
            "languages": parse_result["languages"],
            "replaced_old_context": project.code_indexed if project else False
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting repository: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/ingest/business-docs")
async def ingest_business_docs(project_name: str, files: List[UploadFile] = File(...)):
    """Ingest business documents for a project
    
    Documents are appended to existing documents. Duplicates are handled by
    the deduplication logic in the processor.
    """
    try:
        project_manager.set_current_project(project_name)
        
        logger.info(f"[{project_name}] Processing {len(files)} business documents")
        
        # Use project-specific processor (appends to existing docs)
        from app.business_docs.processor import process_business_docs
        result = await process_business_docs(files, project_name)
        
        # Update project
        project = project_manager.get_project(project_name)
        stats = project.stats.copy()
        stats["business_rules"] = stats.get("business_rules", 0) + result["rules_count"]
        
        project_manager.update_project(project_name, {
            "business_docs_processed": True,
            "stats": stats
        })
        
        return {
            "status": "success",
            "documents_processed": len(files),
            "rules_extracted": result["rules_count"],
            "note": "Documents appended to existing business rules"
        }
    except Exception as e:
        logger.error(f"Error processing business docs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/context/build")
async def build_context(project_name: str):
    """Build unified context for a project
    
    Builds embeddings and cross-mappings for code blocks and business rules.
    This should be called after ingesting code and/or documents.
    """
    try:
        project_manager.set_current_project(project_name)
        
        logger.info(f"[{project_name}] Building unified context")
        
        # Use project-specific context builder
        from app.context_engine.project_builder import build_project_context
        result = build_project_context(project_name)
        
        # Update project
        project = project_manager.get_project(project_name)
        stats = project.stats.copy()
        stats["code_blocks"] = result["code_blocks"]
        stats["business_rules"] = result["business_rules"]
        stats["embeddings"] = result["embeddings_count"]
        
        project_manager.update_project(project_name, {
            "context_built": True,
            "stats": stats
        })
        
        return {
            "status": "success",
            "code_blocks": result["code_blocks"],
            "business_rules": result["business_rules"],
            "embeddings_generated": result["embeddings_count"],
            "time_seconds": result.get("time_seconds", 0)
        }
    except Exception as e:
        logger.error(f"Error building context: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/jira/process")
async def process_jira(project_name: str, tickets: List[Dict[str, Any]]):
    """Process Jira tickets for a project
    
    Duplicate tickets (same ticket_id) are automatically replaced with new data.
    """
    try:
        project_manager.set_current_project(project_name)
        
        if not tickets:
            raise HTTPException(status_code=400, detail="No tickets provided")
        
        logger.info(f"[{project_name}] Processing {len(tickets)} Jira tickets")
        result = process_jira_tickets(tickets, project_name, replace_duplicates=True)
        
        # Update project
        project = project_manager.get_project(project_name)
        stats = project.stats.copy()
        
        # Get total ticket count from database
        from app.database.project_db import project_db
        from app.database.models import Ticket
        db = project_db.get_session(project_name)
        try:
            total_tickets = db.query(Ticket).count()
            stats["tickets_processed"] = total_tickets
        finally:
            db.close()
        
        project_manager.update_project(project_name, {
            "tickets_processed": True,
            "stats": stats
        })
        
        return {
            "status": "success",
            "tickets_processed": result["tickets_processed"],
            "note": "Duplicate tickets replaced with new data"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing Jira tickets: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/sync-issues")
async def sync_issues(project_name: str):
    """Sync Jira issues for a project
    
    This endpoint syncs all issues from the Jira project key associated with this project.
    """
    try:
        project = project_manager.get_project(project_name)
        if not project:
            raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found")
        
        if not project.jira_project_key:
            raise HTTPException(status_code=400, detail=f"Project '{project_name}' does not have a Jira project key configured")
        
        logger.info(f"[{project_name}] Syncing Jira issues from project key: {project.jira_project_key}")
        return await sync_jira_internal(project_name, project.jira_project_key)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing issues: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_name}/tickets/list")
async def list_tickets(project_name: str, state: str = None):
    """List all tickets for a project with optional state filter"""
    try:
        from app.database.project_db import project_db
        from app.database.models import Ticket, RCAResult
        
        db = project_db.get_session(project_name)
        
        try:
            query = db.query(Ticket)
            if state:
                query = query.filter(Ticket.state == state)
            tickets = query.order_by(Ticket.created_at.desc()).all()
            
            # Build set of ticket_ids that already have RCA results
            analyzed_ids = {
                r.ticket_id for r in db.query(RCAResult.ticket_id).all()
            }
            
            ticket_list = [{
                "id": t.id,
                "ticket_id": t.ticket_id,
                "summary": t.summary,
                "description": t.description[:200] + "..." if t.description and len(t.description) > 200 else t.description,
                "priority": t.priority,
                "module": t.module,
                "issue_type": t.issue_type,
                "state": t.state,
                "labels": t.labels,
                "github_issue_number": t.github_issue_number,
                "rca_analyzed": t.ticket_id in analyzed_ids,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "updated_at": t.updated_at.isoformat() if t.updated_at else None
            } for t in tickets]
            
            return {
                "status": "success",
                "tickets": ticket_list,
                "count": len(ticket_list)
            }
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Error listing tickets: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_name}/tickets/{ticket_id}")
async def get_ticket_detail(project_name: str, ticket_id: str):
    """Get details for a specific ticket by ticket_id (e.g., GH-2, PLAN-1)
    
    Args:
        project_name: Name of the project
        ticket_id: Ticket ID (e.g., GH-2, PLAN-1)
    """
    try:
        from app.database.project_db import project_db
        from app.database.models import Ticket, RCAResult
        
        db = project_db.get_session(project_name)
        
        try:
            ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
            
            if not ticket:
                raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found in project '{project_name}'")
            
            # Check if RCA results exist for this ticket
            rca = db.query(RCAResult).filter(RCAResult.ticket_id == ticket_id).first()
            rca_data = None
            if rca:
                rca_data = {
                    "confidence_score": rca.confidence_score,
                    "fix_type": rca.fix_type,
                    "root_cause_type": rca.root_cause_type,
                    "impacted_file": rca.impacted_file,
                    "impacted_method": rca.impacted_method,
                    "code_pointer": rca.code_pointer,
                    "current_logic": rca.current_logic,
                    "business_expected_logic": rca.business_expected_logic,
                    "resolution_logic": rca.resolution_logic,
                    "suggested_code_snippet": rca.suggested_code_snippet,
                    "existing_code_snippet": rca.existing_code_snippet,
                }

            # Check if test cases exist for this ticket
            from app.database.models import TestCaseResult
            tc = db.query(TestCaseResult).filter(TestCaseResult.ticket_id == ticket_id).first()
            test_case_data = None
            if tc:
                test_case_data = {
                    "scenario_title": tc.scenario_title,
                    "scenario_description": tc.scenario_description,
                    "test_cases": tc.test_cases,
                    "generated_at": tc.generated_at.isoformat() if tc.generated_at else None,
                }
            
            return {
                "status": "success",
                "ticket": {
                    "id": ticket.id,
                    "ticket_id": ticket.ticket_id,
                    "summary": ticket.summary,
                    "description": ticket.description,
                    "priority": ticket.priority,
                    "module": ticket.module,
                    "issue_type": ticket.issue_type,
                    "state": ticket.state,
                    "labels": ticket.labels,
                    "github_issue_number": ticket.github_issue_number,
                    "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
                    "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
                    "rca": rca_data,
                    "test_cases": test_case_data,
                }
            }
        finally:
            db.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting ticket details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/rca/analyze")
async def run_rca_analysis(project_name: str, data: Dict[str, Any] = None):
    """Run RCA analysis for a project
    
    Args:
        project_name: Name of the project
        data: Optional dict with 'ticket_ids' list to analyze specific tickets
    """
    try:
        project_manager.set_current_project(project_name)
        
        # Get ticket IDs if provided
        ticket_ids = None
        if data and 'ticket_ids' in data:
            ticket_ids = data['ticket_ids']
            logger.info(f"[{project_name}] Running RCA analysis on selected tickets: {ticket_ids}")
        else:
            logger.info(f"[{project_name}] Running RCA analysis on all tickets")
        
        results = await analyze_tickets(project_name, ticket_ids)
        
        logger.info(f"[{project_name}] Consolidating issues")
        consolidated = consolidate_issues(results)
        
        # Update project
        project = project_manager.get_project(project_name)
        stats = project.stats.copy()
        stats["tickets_analyzed"] = len(results)
        
        project_manager.update_project(project_name, {
            "rca_completed": True,
            "stats": stats
        })
        
        return {
            "status": "success",
            "tickets": results,
            "consolidation": consolidated
        }
    except Exception as e:
        logger.error(f"Error running RCA: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{project_name}/tickets/{ticket_id}/generate-tests")
async def generate_tests_for_ticket(project_name: str, ticket_id: str):
    """Generate test scenario and test cases for a specific ticket using its RCA result."""
    try:
        from app.database.project_db import project_db
        from app.database.models import Ticket, RCAResult, TestCaseResult

        db = project_db.get_session(project_name)
        try:
            ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
            if not ticket:
                raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found")

            rca = db.query(RCAResult).filter(RCAResult.ticket_id == ticket_id).first()
            rca_data = None
            if rca:
                rca_data = {
                    "root_cause_type": rca.root_cause_type,
                    "impacted_file": rca.impacted_file,
                    "impacted_method": rca.impacted_method,
                    "current_logic": rca.current_logic,
                    "business_expected_logic": rca.business_expected_logic,
                    "resolution_logic": rca.resolution_logic,
                    "fix_type": rca.fix_type,
                }
            code_snippet = rca.suggested_code_snippet if rca else None

            result = await generate_test_cases(ticket, rca_data, code_snippet)

            # Upsert — replace existing test cases for this ticket
            existing = db.query(TestCaseResult).filter(TestCaseResult.ticket_id == ticket_id).first()
            if existing:
                existing.scenario_title = result.get("scenario_title", "")
                existing.scenario_description = result.get("scenario_description", "")
                existing.test_cases = result.get("test_cases", [])
            else:
                tc_record = TestCaseResult(
                    ticket_id=ticket_id,
                    scenario_title=result.get("scenario_title", ""),
                    scenario_description=result.get("scenario_description", ""),
                    test_cases=result.get("test_cases", []),
                )
                db.add(tc_record)
            db.commit()

            return {
                "status": "success",
                "ticket_id": ticket_id,
                "scenario_title": result.get("scenario_title"),
                "scenario_description": result.get("scenario_description"),
                "test_cases": result.get("test_cases", []),
            }
        finally:
            db.close()

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating test cases for {ticket_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{project_name}")
async def delete_project(project_name: str):
    """Delete a project and all its data"""
    try:
        project_manager.delete_project(project_name)
        return {"status": "success", "message": f"Project '{project_name}' deleted"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{project_name}/rename")
async def rename_project(project_name: str, data: Dict[str, str]):
    """Rename a project"""
    try:
        new_name = data.get("new_name", "").strip()
        if not new_name:
            raise HTTPException(status_code=400, detail="new_name is required")
        project_manager.rename_project(project_name, new_name)
        return {"status": "success", "old_name": project_name, "new_name": new_name}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error renaming project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def sync_jira_internal(project_name: str, jira_project_key: str = None):
    """Sync Bug issues from Jira into the project database.

    Handles:
    - Atlassian Document Format (ADF) descriptions → plain text
    - Full pagination (fetches every page until exhausted)
    - Upsert: existing tickets are updated, new ones are inserted
    """
    from app.database.project_db import project_db
    from app.database.models import Ticket
    from jira import JIRA
    from jira.exceptions import JIRAError

    # ── Validate config ──────────────────────────────────────────────────────
    jira_base  = (settings.atlassian_base_url  or "").strip()
    jira_token = (settings.atlassian_api_token or "").strip()
    jira_email = (settings.atlassian_email     or "").strip()

    if not (jira_base and jira_token and jira_email):
        raise HTTPException(
            status_code=400,
            detail="Jira integration not configured. Set ATLASSIAN_BASE_URL, "
                   "ATLASSIAN_API_TOKEN and ATLASSIAN_EMAIL in your .env file."
        )

    # ── Resolve project key ──────────────────────────────────────────────────
    if not jira_project_key:
        project = project_manager.get_project(project_name)
        if not project or not project.jira_project_key:
            raise HTTPException(
                status_code=400,
                detail=f"Project '{project_name}' has no Jira project key configured."
            )
        jira_project_key = project.jira_project_key

    jira_project_key = jira_project_key.strip().upper()
    logger.info(f"[{project_name}] Connecting to Jira: {jira_base}, project: {jira_project_key}")

    # ── Helper: ADF → plain text ─────────────────────────────────────────────
    def _adf_to_text(node) -> str:
        """Recursively extract plain text from an Atlassian Document Format node."""
        if node is None:
            return ""
        if isinstance(node, str):
            return node
        if not isinstance(node, dict):
            return str(node)

        node_type = node.get("type", "")
        text = node.get("text", "")

        # Leaf text node
        if node_type == "text":
            return text

        # Recurse into content array
        parts = []
        for child in node.get("content", []):
            parts.append(_adf_to_text(child))

        joined = " ".join(p for p in parts if p)

        # Add newlines for block-level nodes
        if node_type in ("paragraph", "heading", "bulletList", "orderedList",
                         "listItem", "blockquote", "codeBlock", "rule"):
            return joined + "\n"
        return joined

    def _extract_description(raw) -> str:
        if raw is None:
            return ""
        if isinstance(raw, str):
            return raw.strip()
        if isinstance(raw, dict):
            # ADF object
            return _adf_to_text(raw).strip()
        return str(raw).strip()

    # ── Connect ──────────────────────────────────────────────────────────────
    try:
        jira_client = JIRA(
            options={"server": jira_base.rstrip("/")},
            basic_auth=(jira_email, jira_token),
            timeout=30,
        )
        # Quick auth check
        jira_client.myself()
        logger.info(f"[{project_name}] Jira connection OK")
    except JIRAError as e:
        logger.error(f"[{project_name}] Jira auth failed: {e.status_code} {e.text}")
        raise HTTPException(
            status_code=401,
            detail=f"Jira authentication failed (HTTP {e.status_code}). "
                   "Check ATLASSIAN_EMAIL and ATLASSIAN_API_TOKEN in your .env file."
        )

    # ── Fetch all Bug issues (paginated) ─────────────────────────────────────
    jql = f'project = "{jira_project_key}" AND issuetype = Bug ORDER BY created DESC'
    fields_param = "summary,description,priority,components,labels,status,issuetype,created,updated"
    page_size = 100
    start_at = 0
    issues_collected = []

    logger.info(f"[{project_name}] JQL: {jql}")

    try:
        while True:
            batch = jira_client.search_issues(
                jql,
                startAt=start_at,
                maxResults=page_size,
                fields=fields_param,
            )
            if not batch:
                break

            for issue in batch:
                f = issue.fields

                summary     = getattr(f, "summary", "") or ""
                raw_desc    = getattr(f, "description", None)
                description = _extract_description(raw_desc)
                priority    = getattr(getattr(f, "priority",   None), "name", None) or "Medium"
                components  = getattr(f, "components", None) or []
                module      = getattr(components[0], "name", "general") if components else "general"
                labels      = list(getattr(f, "labels", None) or [])

                status_raw  = getattr(getattr(f, "status", None), "name", "") or ""
                sl = status_raw.lower()
                if sl in {"done", "closed", "resolved"}:
                    state = "closed"
                elif sl in {"in progress", "doing", "in review"}:
                    state = "in_progress"
                else:
                    state = "open"

                issues_collected.append({
                    "ticket_id":   issue.key,
                    "summary":     summary,
                    "description": description,
                    "priority":    priority,
                    "module":      module,
                    "labels":      labels,
                    "state":       state,
                    "issue_type":  "Bug",
                })

            logger.info(f"[{project_name}] Fetched {start_at + len(batch)} issues so far…")
            start_at += len(batch)
            if len(batch) < page_size:
                break

    except JIRAError as e:
        logger.error(f"[{project_name}] JQL search failed: {e.status_code} {e.text}")
        raise HTTPException(
            status_code=500,
            detail=f"Jira search failed: {e.text}"
        )

    logger.info(f"[{project_name}] Total bugs fetched: {len(issues_collected)}")

    if not issues_collected:
        return {
            "status": "success",
            "total_issues": 0,
            "issues_processed": 0,
            "message": f"No Bug issues found in Jira project '{jira_project_key}'.",
        }

    # ── Upsert into DB ───────────────────────────────────────────────────────
    result = process_jira_tickets(
        issues_collected,
        project_name=project_name,
        replace_duplicates=True,
    )

    # ── Update project stats ─────────────────────────────────────────────────
    db = project_db.get_session(project_name)
    try:
        total_in_db = db.query(Ticket).count()
    finally:
        db.close()

    proj = project_manager.get_project(project_name)
    stats = proj.stats.copy()
    stats["tickets_processed"] = total_in_db
    project_manager.update_project(project_name, {"stats": stats})

    return {
        "status": "success",
        "total_issues": len(issues_collected),
        "issues_processed": result.get("tickets_processed", 0),
    }
