"""
Test Case Generator
Generates test scenario + 2-3 test cases from a Jira ticket and its RCA result.
"""
import json
import logging
from typing import Dict, Any, Optional

from app.services.azure_openai_client import azure_client

logger = logging.getLogger(__name__)


async def generate_test_cases(
    ticket: Any,
    rca: Optional[Dict[str, Any]],
    code_snippet: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate a test scenario and 2-3 test cases for a ticket.

    Returns:
        {
            "scenario_title": str,
            "scenario_description": str,
            "test_cases": [
                {
                    "title": str,
                    "test_type": "happy_path" | "edge_case" | "failure_case",
                    "steps": [str, ...],
                    "expected_result": str
                },
                ...
            ]
        }
    """

    rca_summary = ""
    if rca:
        rca_summary = f"""
ROOT CAUSE TYPE: {rca.get('root_cause_type', 'N/A')}
IMPACTED FILE: {rca.get('impacted_file', 'N/A')}
IMPACTED METHOD: {rca.get('impacted_method', 'N/A')}
CURRENT LOGIC: {rca.get('current_logic', 'N/A')}
EXPECTED LOGIC: {rca.get('business_expected_logic', 'N/A')}
RESOLUTION: {rca.get('resolution_logic', 'N/A')}
FIX TYPE: {rca.get('fix_type', 'N/A')}
"""

    code_context = ""
    if code_snippet:
        code_context = f"\nRELEVANT CODE:\n```\n{code_snippet[:1500]}\n```"

    system_prompt = """You are a Senior QA Engineer specializing in generating precise, actionable test cases.

Given a Jira ticket and its Root Cause Analysis, generate:
1. ONE test scenario that describes the overall testing objective
2. EXACTLY 3 test cases: one happy path, one edge case, one failure/negative case

RULES:
- Be specific to the actual ticket content and RCA findings
- Steps must be concrete and executable
- Expected results must be verifiable
- Return ONLY valid JSON, no markdown, no extra text

OUTPUT FORMAT:
{
  "scenario_title": "short scenario title",
  "scenario_description": "2-3 sentence description of what is being tested and why",
  "test_cases": [
    {
      "title": "test case title",
      "test_type": "happy_path",
      "steps": ["Step 1: ...", "Step 2: ...", "Step 3: ..."],
      "expected_result": "what should happen"
    },
    {
      "title": "test case title",
      "test_type": "edge_case",
      "steps": ["Step 1: ...", "Step 2: ..."],
      "expected_result": "what should happen"
    },
    {
      "title": "test case title",
      "test_type": "failure_case",
      "steps": ["Step 1: ...", "Step 2: ..."],
      "expected_result": "what should happen"
    }
  ]
}"""

    user_prompt = f"""TICKET ID: {ticket.ticket_id}
PRIORITY: {ticket.priority}
MODULE: {ticket.module or 'N/A'}

SUMMARY:
{ticket.summary}

DESCRIPTION:
{ticket.description or 'N/A'}
{rca_summary}{code_context}

Generate the test scenario and 3 test cases. Return ONLY JSON."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        response = azure_client.chat_completion(messages, temperature=0.2, max_tokens=2000)

        if not response:
            raise ValueError("Empty response from Groq API")

        raw = response.strip()
        if raw.startswith("```json"):
            raw = raw[7:]
        if raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        result = json.loads(raw)
        result["ticket_id"] = ticket.ticket_id
        return result

    except json.JSONDecodeError as e:
        logger.error(f"[{ticket.ticket_id}] Failed to parse test case response: {e}")
        return _fallback_result(ticket)
    except Exception as e:
        logger.error(f"[{ticket.ticket_id}] Test case generation failed: {e}")
        return _fallback_result(ticket)


def _fallback_result(ticket: Any) -> Dict[str, Any]:
    return {
        "ticket_id": ticket.ticket_id,
        "scenario_title": f"Test scenario for {ticket.ticket_id}",
        "scenario_description": f"Verify the fix for: {ticket.summary}",
        "test_cases": [
            {
                "title": "Happy path verification",
                "test_type": "happy_path",
                "steps": ["Set up valid preconditions", "Execute the main flow", "Verify the outcome"],
                "expected_result": "System behaves as expected per business requirements",
            },
            {
                "title": "Edge case handling",
                "test_type": "edge_case",
                "steps": ["Set up boundary conditions", "Execute with edge input", "Verify handling"],
                "expected_result": "System handles edge case gracefully without errors",
            },
            {
                "title": "Failure scenario",
                "test_type": "failure_case",
                "steps": ["Set up invalid preconditions", "Attempt the operation", "Verify error handling"],
                "expected_result": "System returns appropriate error and does not crash",
            },
        ],
    }
