from pathlib import Path

from app.core.database import SessionLocal
from app.schemas.runbook import RunbookIngest
from app.services.runbook_service import ingest_runbook


def main() -> None:
    path = Path(__file__).resolve().parents[1] / "docs" / "runbooks" / "payment-service-troubleshooting.md"
    content = path.read_text(encoding="utf-8")
    db = SessionLocal()
    try:
        runbook = ingest_runbook(
            db,
            RunbookIngest(
                title="Payment Service Troubleshooting Runbook",
                service_name="payment-service",
                source="docs/runbooks/payment-service-troubleshooting.md",
                content=content,
            ),
        )
        print(f"Ingested runbook {runbook.id}: {runbook.title}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
