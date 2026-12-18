
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.metric import (
    IncidentMetricAnalysisResponse,
    MetricHealthResponse,
)
from app.services.metric_service import get_metrics_by_incident
from app.models.incident import Incident


THRESHOLDS = {
    "cpu_usage": (70, 85, "%"),
    "memory_usage": (75, 90, "%"),
    "request_latency": (300, 1000, "ms"),
    "error_rate": (1, 5, "%"),
    "db_connection_usage": (70, 90, "%"),
}


def assess_metric(metric_name: str, value: float) -> tuple[str, str]:
    thresholds = THRESHOLDS[metric_name]
    degraded_threshold, critical_threshold, _ = thresholds

    if value > critical_threshold:
        return "CRITICAL", "HIGH"

    if value >= degraded_threshold:
        return "DEGRADED", "MEDIUM"

    return "HEALTHY", "LOW"


def normalize_metric_unit(unit: str) -> str:
    normalized = unit.strip().lower()

    aliases = {
        "percent": "%",
        "percentage": "%",
        "%": "%",
        "milliseconds": "ms",
        "millisecond": "ms",
        "ms": "ms",
    }

    return aliases.get(normalized, normalized)


def analyze_incident_metrics(
    db: Session,
    incident_id: UUID,
) -> IncidentMetricAnalysisResponse:

    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if incident is None:
        raise ValueError("Incident not found")

    metrics = get_metrics_by_incident(db, incident_id)
    
    if not metrics:
        return IncidentMetricAnalysisResponse(
            incident_id=incident_id,
            total_metrics=0,
            services_analyzed=0,
            service_health={},
            overall_health="UNKNOWN",
            overall_risk_level="LOW",
            recommendation="No infrastructure metrics are available for this incident.",
            analysis_timestamp=datetime.now(timezone.utc),
        )

    latest_metrics = {}

    for metric in metrics:
        key = (metric.service_name, metric.metric_name)

        if key not in latest_metrics:
            latest_metrics[key] = metric

    metrics_by_service = {}

    for metric in latest_metrics.values():
        metrics_by_service.setdefault(
            metric.service_name, {}
        )[metric.metric_name] = metric

    service_health = {}

    for service_name, service_metrics in metrics_by_service.items():
        values = {
            "cpu_usage": None,
            "memory_usage": None,
            "request_latency": None,
            "error_rate": None,
            "db_connection_usage": None,
        }

        findings = []
        health_levels = []
        risk_levels = []

        for metric_name, metric in service_metrics.items():
            if metric_name not in THRESHOLDS:
                continue

            expected_unit = THRESHOLDS[metric_name][2]

            if normalize_metric_unit(metric.unit) != normalize_metric_unit(
                expected_unit
                ):
                findings.append(
                    f"{metric_name} has an unexpected unit: {metric.unit}."
                )
                continue

            values[metric_name] = metric.metric_value

            health, risk = assess_metric(
                metric_name,
                metric.metric_value,
            )

            health_levels.append(health)
            risk_levels.append(risk)

            if health != "HEALTHY":
                findings.append(
                    f"{metric_name} is {health.lower()}: "
                    f"{metric.metric_value} {metric.unit}."
                )

        if "CRITICAL" in health_levels:
            health = "CRITICAL"
            risk = "HIGH"
            risk_score = 100
            recommendation = (
                f"Immediately investigate critical infrastructure "
                f"conditions affecting {service_name}."
            )
        elif "DEGRADED" in health_levels:
            health = "DEGRADED"
            risk = "MEDIUM"
            risk_score = 50
            recommendation = (
                f"Investigate degraded infrastructure metrics "
                f"for {service_name}."
            )
        elif health_levels:
            health = "HEALTHY"
            risk = "LOW"
            risk_score = 0
            recommendation = (
                f"Continue monitoring {service_name}."
            )
        else:
            health = "UNKNOWN"
            risk = "LOW"
            risk_score = 0
            recommendation = (
                f"No valid supported metrics are available "
                f"for {service_name}."
            )

        service_health[service_name] = MetricHealthResponse(
            service_name=service_name,
            **values,
            health=health,
            risk_level=risk,
            risk_score=risk_score,
            findings=findings,
            recommendation=recommendation,
        )

    health_values = [
        service.health for service in service_health.values()
    ]

    if "CRITICAL" in health_values:
        overall_health = "CRITICAL"
        overall_risk = "HIGH"
        recommendation = (
            "Immediately investigate critical infrastructure "
            "conditions across affected services."
        )
    elif "DEGRADED" in health_values:
        overall_health = "DEGRADED"
        overall_risk = "MEDIUM"
        recommendation = (
            "Investigate degraded infrastructure conditions "
            "and monitor affected services."
        )
    elif "HEALTHY" in health_values:
        overall_health = "HEALTHY"
        overall_risk = "LOW"
        recommendation = (
            "Infrastructure metrics are within configured "
            "thresholds. Continue monitoring."
        )
    else:
        overall_health = "UNKNOWN"
        overall_risk = "LOW"
        recommendation = (
            "No valid supported infrastructure metrics "
            "are available for analysis."
        )

    return IncidentMetricAnalysisResponse(
        incident_id=incident_id,
        total_metrics=len(metrics),
        services_analyzed=len(service_health),
        service_health=service_health,
        overall_health=overall_health,
        overall_risk_level=overall_risk,
        recommendation=recommendation,
        analysis_timestamp=datetime.now(timezone.utc),
        structured_evidence=[
            {
                "evidence_id": str(metric.id),
                "source_type": "metric",
                "observation": (
                    f"{metric.metric_name}: "
                    f"{metric.metric_value} {metric.unit}"
                ),
                "observed_at": metric.timestamp,
                "service_name": metric.service_name,
                "incident_id": str(metric.incident_id),
            }
            for metric in metrics
            ],
    )
