"""OpsPilot AI MCP server. All remediation tools create records only; none execute changes."""
from uuid import UUID

from mcp.server.fastmcp import FastMCP

from app.core.database import SessionLocal
from app.services.investigation_graph_service import run_multi_agent_investigation
from app.services.remediation_service import generate_remediation_recommendations
from app.services.runbook_service import search_runbooks
from app.schemas.remediation_action import RemediationActionCreate
from app.services.remediation_action_service import create_remediation_action


def json_safe(value):
    import json
    from datetime import date, datetime
    from uuid import UUID
    return json.loads(json.dumps(value, default=lambda item: item.isoformat() if isinstance(item, (date, datetime)) else str(item) if isinstance(item, UUID) else str(item)))


mcp = FastMCP("OpsPilot AI")


@mcp.tool()
def investigate_incident(incident_id: str) -> dict:
    """Run the evidence-based multi-agent investigation for an existing incident."""
    db = SessionLocal()
    try:
        result = run_multi_agent_investigation(db, UUID(incident_id))
        return json_safe(result)
    finally:
        db.close()


@mcp.tool()
def recommend_remediation(incident_id: str) -> dict:
    """Generate advisory remediation recommendations; no action is executed."""
    db = SessionLocal()
    try:
        investigation = run_multi_agent_investigation(db, UUID(incident_id))
        result = generate_remediation_recommendations(investigation)
        return result.model_dump(mode="json")
    finally:
        db.close()


@mcp.tool()
def search_troubleshooting_runbooks(query: str, service_name: str | None = None) -> dict:
    """Retrieve relevant runbook passages and an answer grounded in those passages."""
    db = SessionLocal()
    try:
        result = search_runbooks(db, query=query, service_name=service_name, top_k=5)
        return result.model_dump(mode="json")
    finally:
        db.close()


@mcp.tool()
def create_pending_remediation(
    incident_id: str,
    hypothesis_title: str,
    action: str,
    category: str,
    priority: str,
    rationale: str,
) -> dict:
    """Record a proposed remediation in PENDING_APPROVAL state. It does not execute it."""
    payload = RemediationActionCreate(
        incident_id=UUID(incident_id),
        hypothesis_title=hypothesis_title,
        action=action,
        category=category,
        priority=priority,
        rationale=rationale,
    )
    db = SessionLocal()
    try:
        record = create_remediation_action(db, payload)
        if record is None:
            return {"error": "Incident not found"}
        return {
            "id": str(record.id),
            "incident_id": str(record.incident_id),
            "status": record.status,
            "action": record.action,
            "message": "Recorded for human approval; no remediation was executed.",
        }
    finally:
        db.close()


if __name__ == "__main__":
    mcp.run(transport="stdio")
