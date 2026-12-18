from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.schemas.runbook import RunbookIngest
from app.services.runbook_service import ingest_runbook, search_runbooks


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_ingest_and_retrieve_relevant_runbook_chunk():
    db = _session()
    try:
        doc = ingest_runbook(
            db,
            RunbookIngest(
                title="Payment database timeout guide",
                service_name="payment-service",
                content=(
                    "When payment requests fail with database connection timeouts, "
                    "inspect active database connections and connection pool usage. "
                    "Review database latency, network connectivity, and timeout logs. "
                    "Compare the error rate and request latency with service baselines."
                ),
            ),
        )
        result = search_runbooks(
            db,
            query="payment database connection timeout",
            service_name="payment-service",
            generate_answer=False,
        )
        assert doc.id is not None
        assert result.results
        assert result.results[0].title == "Payment database timeout guide"
        assert "connection pool" in result.results[0].content
        assert result.retrieval_method == "BM25 lexical retrieval"
    finally:
        db.close()


def test_unmatched_query_returns_no_results():
    db = _session()
    try:
        result = search_runbooks(db, "kubernetes ingress certificate rotation", generate_answer=False)
        assert result.results == []
        assert "No matching" in result.answer
    finally:
        db.close()
