
from sqlalchemy.orm import Session

from app.schemas.incident import IncidentCreate, IncidentSeverity
from app.schemas.log import LogCreate, LogLevel
from app.schemas.metric import MetricCreate
from app.schemas.deployment import (
    DeploymentCreate,
    DeploymentStatus,
)
from app.schemas.scenario import ScenarioType

from app.services.incident_service import create_incident
from app.services.log_service import create_log
from app.services.metric_service import create_metric
from app.services.deployment_service import create_deployment


def generate_scenario(
    db: Session,
    scenario: ScenarioType,
) -> dict:

    if scenario == ScenarioType.PAYMENT_FAILURE_AFTER_DEPLOYMENT:

        # Create deployment before incident so it falls within
        # the 24-hour deployment correlation window.
        deployment = create_deployment(
            db,
            DeploymentCreate(
                service_name="payment-service",
                version="v2.4.0",
                environment="production",
                status=DeploymentStatus.SUCCESS,
            ),
        )

        incident_data = IncidentCreate(
            title="Payment service failure after deployment",
            description=(
                "Payment service is experiencing increased failures "
                "following a recent deployment."
            ),
            service_name="payment-service",
            severity=IncidentSeverity.P1,
        )

        incident = create_incident(db, incident_data)

        logs = [
            LogCreate(
                service_name="payment-service",
                level=LogLevel.ERROR,
                message="HTTP 500 error while processing payment",
                incident_id=incident.id,
            ),
            LogCreate(
                service_name="payment-service",
                level=LogLevel.ERROR,
                message="Database connection timeout during payment processing",
                incident_id=incident.id,
            ),
            LogCreate(
                service_name="payment-service",
                level=LogLevel.WARNING,
                message="Payment query execution time exceeded threshold",
                incident_id=incident.id,
            ),
            LogCreate(
                service_name="notification-service",
                level=LogLevel.ERROR,
                message="Failed to send payment confirmation",
                incident_id=incident.id,
            ),
            LogCreate(
                service_name="payment-service",
                level=LogLevel.CRITICAL,
                message="Payment transaction processing unavailable",
                incident_id=incident.id,
            ),
        ]

        for log_data in logs:
            create_log(db, log_data)

        metrics = [
            MetricCreate(
                service_name="payment-service",
                metric_name="cpu_usage",
                metric_value=95.0,
                unit="percent",
                incident_id=incident.id,
            ),
            MetricCreate(
                service_name="payment-service",
                metric_name="request_latency",
                metric_value=2500.0,
                unit="ms",
                incident_id=incident.id,
            ),
            MetricCreate(
                service_name="payment-service",
                metric_name="error_rate",
                metric_value=35.0,
                unit="percent",
                incident_id=incident.id,
            ),
            MetricCreate(
                service_name="payment-service",
                metric_name="memory_usage",
                metric_value=92.0,
                unit="percent",
                incident_id=incident.id,
            ),
        ]

        for metric_data in metrics:
            create_metric(db, metric_data)

        return {
            "scenario": scenario,
            "incident_id": incident.id,
            "deployment_id": deployment.id,
            "logs_created": len(logs),
            "metrics_created": len(metrics),
            "deployments_created": 1,
            "message": "Payment failure scenario generated successfully.",
        }

    raise ValueError("Unsupported scenario")
