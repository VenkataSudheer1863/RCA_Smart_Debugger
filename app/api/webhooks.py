"""
GitHub & Jira Webhook Handler
Handles GitHub webhook events for repository updates and issue management,
plus Jira webhook events for Jira ticket ingestion.
"""
from fastapi import APIRouter, HTTPException, Request, Header
from typing import Optional
import logging
import hmac
import hashlib
import json

from app.config import settings
from app.project_manager import project_manager
from app.github.clone import clone_repository
from app.parsers.orchestrator import parse_repository
from app.context_engine.project_builder import build_project_context
from app.database.project_db import project_db
from app.database.models import Ticket
from app.embeddings.generator import embedding_generator
from app.vector_store.project_faiss import clear_project_code_context
from app.jira.processor import process_jira_tickets

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

def verify_signature(payload_body: bytes, signature_header: str, secret: str) -> bool:
    """Verify GitHub webhook signature"""
    if not signature_header:
        return False
    
    hash_object = hmac.new(secret.encode('utf-8'), msg=payload_body, digestmod=hashlib.sha256)
    expected_signature = "sha256=" + hash_object.hexdigest()
    return hmac.compare_digest(expected_signature, signature_header)

@router.post("/github")
async def github_webhook(
    request: Request,
    x_github_event: Optional[str] = Header(None),
    x_hub_signature_256: Optional[str] = Header(None)
):
    """
    GitHub webhook endpoint
    
    Handles events:
    - push: Rebuild repository context
    - issues: Create/update issue
    - issue_comment: Store issue comment
    - pull_request: Track PR
    - release: Track release
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        payload = json.loads(body.decode('utf-8'))
        
        # Optional: Verify webhook signature (if secret is configured)
        # webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")
        # if webhook_secret:
        #     if not verify_signature(body, x_hub_signature_256, webhook_secret):
        #         raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Extract repository info
        repo_info = payload.get('repository', {})
        repo_url = repo_info.get('html_url')
        repo_name = repo_info.get('name')
        
        # Find project by repository URL
        project_name = None
        for name in project_manager.list_projects():
            project = project_manager.get_project(name)
            if project and project.repo_url:
                # Normalize URLs for comparison (remove trailing slashes, .git suffix)
                project_repo = project.repo_url.rstrip('/').replace('.git', '')
                webhook_repo = repo_url.rstrip('/').replace('.git', '')
                
                if project_repo == webhook_repo:
                    project_name = name
                    break
        
        if not project_name:
            logger.warning(f"No project found for repository: {repo_url}")
            return {
                "status": "ignored",
                "message": f"No project configured for repository {repo_url}. Please create a project with this repository URL first."
            }
        
        logger.info(f"[{project_name}] Received GitHub webhook event: {x_github_event}")
        
        # Handle different event types
        if x_github_event == "push":
            return await handle_push_event(project_name, payload)
        
        elif x_github_event == "issues":
            return await handle_issues_event(project_name, payload)
        
        elif x_github_event == "issue_comment":
            return await handle_issue_comment_event(project_name, payload)
        
        elif x_github_event == "pull_request":
            return await handle_pull_request_event(project_name, payload)
        
        elif x_github_event == "release":
            return await handle_release_event(project_name, payload)
        
        else:
            logger.info(f"Unhandled event type: {x_github_event}")
            return {"status": "ignored", "event": x_github_event}
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def handle_push_event(project_name: str, payload: dict):
    """Handle push event - rebuild repository context"""
    try:
        ref = payload.get('ref', '')
        commits = payload.get('commits', [])
        
        logger.info(f"[{project_name}] Processing push event: {ref} with {len(commits)} commits")
        
        # Set current project
        project_manager.set_current_project(project_name)
        
        # Get project info
        project = project_manager.get_project(project_name)
        if not project or not project.repo_path:
            return {"status": "error", "message": "Project has no repository configured"}
        
        # Clear old code context
        logger.info(f"[{project_name}] Clearing old code context")
        project_db.clear_code_metadata(project_name)
        clear_project_code_context(project_name, embedding_generator.dimension)
        
        # Pull latest changes and re-parse
        logger.info(f"[{project_name}] Pulling latest changes")
        repo_path = clone_repository(project.repo_path, project_name, replace_existing=True)
        
        logger.info(f"[{project_name}] Re-parsing repository")
        parse_result = parse_repository(repo_path, project_name)
        
        # Rebuild context
        logger.info(f"[{project_name}] Rebuilding context")
        context_result = build_project_context(project_name)
        
        # Update project stats
        project_manager.update_project(project_name, {
            "repo_path": repo_path,
            "code_indexed": True,
            "context_built": True,
            "stats": {
                "files_parsed": parse_result["total_files"],
                "languages": parse_result["languages"],
                "embeddings": context_result["embeddings_count"]
            }
        })
        
        return {
            "status": "success",
            "event": "push",
            "project": project_name,
            "files_parsed": parse_result["total_files"],
            "embeddings_updated": context_result["embeddings_count"],
            "commits": len(commits)
        }
    
    except Exception as e:
        logger.error(f"[{project_name}] Error handling push event: {str(e)}")
        return {"status": "error", "message": str(e)}

async def handle_issues_event(project_name: str, payload: dict):
    """Handle issues event - create or update issue"""
    try:
        action = payload.get('action')
        issue = payload.get('issue', {})
        
        issue_id = f"GH-{issue.get('number')}"
        title = issue.get('title', '')
        description = issue.get('body', '')
        state = issue.get('state', 'open')
        labels = [label.get('name') for label in issue.get('labels', [])]
        
        logger.info(f"[{project_name}] Processing issue event: {action} - {issue_id}")
        
        # Store issue in database
        db = project_db.get_session(project_name)
        try:
            # Check if issue exists
            existing_issue = db.query(Ticket).filter(Ticket.ticket_id == issue_id).first()
            
            if existing_issue:
                # Update existing issue
                existing_issue.summary = title
                existing_issue.description = description
                existing_issue.priority = "High" if "bug" in labels else "Medium"
                existing_issue.module = labels[0] if labels else "general"
            else:
                # Create new issue
                # Generate embedding for issue
                issue_text = f"{title}\n{description}"
                embedding = embedding_generator.generate_single_embedding(issue_text)
                
                new_issue = Ticket(
                    ticket_id=issue_id,
                    summary=title,
                    description=description,
                    priority="High" if "bug" in labels else "Medium",
                    module=labels[0] if labels else "general",
                    embedding_id=len(embedding)  # Placeholder
                )
                db.add(new_issue)
            
            db.commit()
            
            return {
                "status": "success",
                "event": "issues",
                "action": action,
                "project": project_name,
                "issue_id": issue_id,
                "state": state
            }
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"[{project_name}] Error handling issues event: {str(e)}")
        return {"status": "error", "message": str(e)}

async def handle_issue_comment_event(project_name: str, payload: dict):
    """Handle issue comment event - store comment"""
    try:
        action = payload.get('action')
        issue = payload.get('issue', {})
        comment = payload.get('comment', {})
        
        issue_id = f"GH-{issue.get('number')}"
        comment_text = comment.get('body', '')
        
        logger.info(f"[{project_name}] Processing comment event: {action} - {issue_id}")
        
        # Update issue description with comment
        db = project_db.get_session(project_name)
        try:
            existing_issue = db.query(Ticket).filter(Ticket.ticket_id == issue_id).first()
            
            if existing_issue:
                # Append comment to description
                if existing_issue.description:
                    existing_issue.description += f"\n\n--- Comment ---\n{comment_text}"
                else:
                    existing_issue.description = comment_text
                
                db.commit()
        
        finally:
            db.close()
        
        return {
            "status": "success",
            "event": "issue_comment",
            "action": action,
            "project": project_name,
            "issue_id": issue_id
        }
    
    except Exception as e:
        logger.error(f"[{project_name}] Error handling comment event: {str(e)}")
        return {"status": "error", "message": str(e)}

async def handle_pull_request_event(project_name: str, payload: dict):
    """Handle pull request event"""
    action = payload.get('action')
    pr = payload.get('pull_request', {})
    pr_number = pr.get('number')
    
    logger.info(f"[{project_name}] Processing PR event: {action} - PR #{pr_number}")
    
    return {
        "status": "success",
        "event": "pull_request",
        "action": action,
        "project": project_name,
        "pr_number": pr_number
    }

async def handle_release_event(project_name: str, payload: dict):
    """Handle release event"""
    action = payload.get('action')
    release = payload.get('release', {})
    tag_name = release.get('tag_name')
    
    logger.info(f"[{project_name}] Processing release event: {action} - {tag_name}")
    
    return {
        "status": "success",
        "event": "release",
        "action": action,
        "project": project_name,
        "tag": tag_name
    }

@router.post("/jira")
async def jira_webhook(
    request: Request,
    x_event_type: Optional[str] = Header(None),
):
    """Jira webhook endpoint

    Expected events: jira:issue_created, jira:issue_updated, etc.
    Maps Jira issues into Ticket records for the configured project.
    """
    try:
        body = await request.json()
        webhook_event = body.get("webhookEvent") or x_event_type

        # Only process issue events
        if not webhook_event or not webhook_event.startswith("jira:issue_"):
            return {"status": "ignored", "reason": f"Unsupported webhook event: {webhook_event}"}

        issue = body.get("issue") or {}
        fields = issue.get("fields") or {}
        issue_key = issue.get("key")
        if not issue_key:
            raise HTTPException(status_code=400, detail="Missing issue key in Jira webhook payload")

        project_key = issue_key.split("-")[0]
        configured_key = (settings.project_key or "").upper()
        if configured_key and project_key.upper() != configured_key:
            # Ignore issues for other Jira projects
            return {"status": "ignored", "reason": f"Project key {project_key} does not match configured {configured_key}"}

        # Map Jira status to ticket state
        status_name = (fields.get("status") or {}).get("name", "").lower()
        if status_name in {"done", "closed", "resolved"}:
            state = "closed"
        elif status_name in {"in progress", "doing"}:
            state = "in_progress"
        else:
            state = "open"

        # Priority
        priority = (fields.get("priority") or {}).get("name") or "Medium"

        # Module from first component name, if any
        components = fields.get("components") or []
        module = components[0].get("name") if components else "general"

        # Labels
        labels = fields.get("labels") or []

        summary = fields.get("summary") or ""
        description = fields.get("description") or ""

        ticket_data = {
            "ticket_id": issue_key,
            "summary": summary,
            "description": description,
            "priority": priority,
            "module": module,
            "labels": labels,
            "state": state,
        }

        # Use backend project name corresponding to Jira key (e.g. PLAN -> "plan")
        backend_project_name = project_key.lower()

        # Ensure project exists before processing
        project = project_manager.get_project(backend_project_name)
        if not project:
            logger.warning(f"No backend project found for Jira project {project_key} (expected '{backend_project_name}')")
            raise HTTPException(status_code=404, detail=f"Project '{backend_project_name}' not found for Jira ticket {issue_key}")

        result = process_jira_tickets([ticket_data], project_name=backend_project_name)
        return {"status": "processed", "project": backend_project_name, **result}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error handling Jira webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
