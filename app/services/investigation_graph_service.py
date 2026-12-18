
from uuid import UUID

from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.schemas.investigation import InvestigationGraphState
from app.services.investigation_service import analyze_incident_logs
from app.services.metric_analysis_service import analyze_incident_metrics
from app.services.deployment_correlation_service import (
    correlate_incident_deployments,
)
from app.services.evidence_quality_service import (
    assess_evidence_quality,
)
from app.services.llm_root_cause_service import (
    analyze_root_cause_with_llm,
)
from app.models.incident import Incident

from app.services.confidence_calibration_service import (
    calibrate_hypothesis_confidence,
)

from app.services.hypothesis_evaluation_service import (
    evaluate_hypothesis_evidence,
)

def build_investigation_graph(db: Session):

    # Agent 1: Investigate application logs.
    def log_agent(state: InvestigationGraphState):
        analysis = analyze_incident_logs(
            db,
            UUID(state["incident_id"]),
        )

        findings = []

        if analysis["risk_level"] != "LOW":
            findings.append(
                f"Log risk: {analysis['risk_level']}. "
                f"{analysis['recommendation']}"
            )

        if analysis["has_critical_logs"]:
            findings.append("Critical log entries were detected.")

        if not findings:
            findings.append("No elevated log risk detected.")


        return {
              "log_findings": findings,
              "log_evidence": [
                        item.model_dump()
                        if hasattr(item, "model_dump")
                        else item
                        for item in analysis.get("structured_evidence", [])
                    ],
        }
        
    # Agent 2: Investigate infrastructure metrics.
    def metrics_agent(state: InvestigationGraphState):
        analysis = analyze_incident_metrics(
            db,
            UUID(state["incident_id"]),
        )

        findings = []

        for service_name, service in analysis.service_health.items():
            for finding in service.findings:
                findings.append(f"{service_name}: {finding}")

        if not findings:
            findings.append(
                "No degraded infrastructure metrics detected."
            )

        return {
            "metric_findings": findings,
            "metric_evidence": [
                item.model_dump()
                for item in getattr(analysis, "structured_evidence", [])
            ],
        }
        
    # Agent 3: Investigate deployment history.
    def deployment_agent(state: InvestigationGraphState):
        analysis = correlate_incident_deployments(
            db,
            UUID(state["incident_id"]),
        )

        deployment_evidence = [
            {
                "evidence_id": str(item["deployment_id"]),
                "source_type": "deployment",
                "observation": (
                    f"Deployment {item['version']} in "
                    f"{item['environment']} with status "
                    f"{item['status']}"
                ),
                "observed_at": item["deployed_at"],
                "service_name": analysis["service_name"],
                "incident_id": str(analysis["incident_id"]),
            }
            for item in analysis.get("related_deployments", [])
        ]

        return {
            "deployment_findings": [
                analysis["finding"]
            ],
            "deployment_evidence": deployment_evidence,
        }
        
    # Agent 4: Assess the quality of collected evidence.
    def evidence_quality_agent(state: InvestigationGraphState):
        structured_evidence = (
            state["log_evidence"]
            + state["metric_evidence"]
            + state["deployment_evidence"]
        )

        assessment = assess_evidence_quality(
            log_findings=state["log_findings"],
            metric_findings=state["metric_findings"],
            deployment_findings=state["deployment_findings"],
            structured_evidence=structured_evidence,
            incident_created_at=state["incident_created_at"],
        )

        return {
            "evidence_quality": assessment.model_dump(),
            "structured_evidence": structured_evidence,
        }

    # Agent 5: Correlate evidence and generate hypotheses.
    def root_cause_agent(state: InvestigationGraphState):
        hypotheses = []

        deployment_detected = any(
            item.get("source_type") == "deployment"
            and "production" in item.get("observation", "").lower()
            and "success" in item.get("observation", "").lower()
            for item in state["structured_evidence"]
        )

        critical_logs = any(
            "critical" in finding.lower()
            or "high" in finding.lower()
            for finding in state["log_findings"]
        )

        degraded_metrics = any(
            (
                "degraded" in finding.lower()
                or "critical" in finding.lower()
            )
            and "no degraded infrastructure metrics detected"
            not in finding.lower()
            for finding in state["metric_findings"]
        )

        if deployment_detected:
            hypotheses.append({
                "title": "Possible deployment-related regression",
                "confidence_score": 0.35,
                "supporting_evidence": state["deployment_findings"],
                "contradicting_evidence": [],
            })

        if degraded_metrics:
            hypotheses.append({
                "title": "Infrastructure resource pressure",
                "confidence_score": 0.80 if critical_logs else 0.65,
                "supporting_evidence": state["metric_findings"],
                "contradicting_evidence": [],
            })

        if critical_logs:
            hypotheses.append({
                "title": "Application or dependency failure",
                "confidence_score": 0.70,
                "supporting_evidence": state["log_findings"],
                "contradicting_evidence": [],
            })

        hypotheses.sort(
            key=lambda item: item["confidence_score"],
            reverse=True,
        )

        fallback_hypotheses = hypotheses.copy()

        fallback_summary = (
            f"Leading hypothesis: {hypotheses[0]['title']}. "
            "This is a rule-based assessment and requires "
            "further investigation before confirming causality."
            if hypotheses
            else "Insufficient evidence to identify a likely root cause."
        )

        
        def attach_evidence_evaluations(items):
            evaluated_hypotheses = []

            for hypothesis in items:
                evaluation = evaluate_hypothesis_evidence(
                    hypothesis=hypothesis,
                    structured_evidence=state["structured_evidence"],
                )

                evaluated_hypothesis = hypothesis.copy()
                evaluated_hypothesis["evidence_evaluation"] = (
                    evaluation.model_dump()
                )

                evaluated_hypotheses.append(evaluated_hypothesis)

            return evaluated_hypotheses

        try:
            llm_result = analyze_root_cause_with_llm(
                log_findings=state["log_findings"],
                metric_findings=state["metric_findings"],
                deployment_findings=state["deployment_findings"],
            )

            if not llm_result.hypotheses:
                raise ValueError(
                    "LLM returned no supported root-cause hypotheses."
                )

            hypotheses = [
                {
                    "title": item.title,
                    "description": item.description,
                    "confidence_score": item.confidence_score,
                    "supporting_evidence": item.supporting_evidence,
                    "contradicting_evidence": item.contradicting_evidence,
                }
                for item in llm_result.hypotheses
            ]

            hypotheses = attach_evidence_evaluations(hypotheses)

            hypotheses = calibrate_hypothesis_confidence(
                hypotheses=hypotheses,
                evidence_quality=state["evidence_quality"],
            )
            
            return {
                "root_cause_hypotheses": hypotheses,
                "investigation_summary": llm_result.reasoning,
                "analysis_source": "llm",
            }

        except Exception as exc:
            print(
                f"LLM root-cause analysis failed; "
                f"using deterministic fallback: {exc}"
            )

            hypotheses = fallback_hypotheses

        hypotheses = attach_evidence_evaluations(hypotheses)

        hypotheses = calibrate_hypothesis_confidence(
            hypotheses=hypotheses,
            evidence_quality=state["evidence_quality"],
        )
        
        return {
            "root_cause_hypotheses": hypotheses,
            "investigation_summary": fallback_summary,
            "analysis_source": "deterministic_fallback",
        }


    workflow = StateGraph(InvestigationGraphState)

    workflow.add_node("log_agent", log_agent)
    workflow.add_node("metrics_agent", metrics_agent)
    workflow.add_node("deployment_agent", deployment_agent)
    workflow.add_node("evidence_quality_agent", evidence_quality_agent)
    workflow.add_node("root_cause_agent", root_cause_agent)

    # Collect evidence independently.
    workflow.add_edge(START, "log_agent")
    workflow.add_edge(START, "metrics_agent")
    workflow.add_edge(START, "deployment_agent")

    # Assess evidence after all three collection agents finish.
    workflow.add_edge(
        ["log_agent", "metrics_agent", "deployment_agent"],
        "evidence_quality_agent",
    )

    # Run root-cause synthesis after quality assessment.
    workflow.add_edge(
        "evidence_quality_agent",
        "root_cause_agent",
    )

    workflow.add_edge("root_cause_agent", END)

    return workflow.compile()


def run_multi_agent_investigation(
    db: Session,
    incident_id: UUID,
):
    graph = build_investigation_graph(db)

    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
        if db is not None
        else None
    )

    initial_state: InvestigationGraphState = {
        "incident_id": str(incident_id),
        "incident_created_at": (
            incident.created_at if incident else None
        ),
        "log_findings": [],
        "metric_findings": [],
        "deployment_findings": [],
        "evidence_quality": {},
        "root_cause_hypotheses": [],
        "investigation_summary": "",
        "analysis_source": "deterministic_fallback",
        "log_evidence": [],
        "metric_evidence": [],
        "deployment_evidence": [],
        "structured_evidence": [],
    }

    return graph.invoke(initial_state)