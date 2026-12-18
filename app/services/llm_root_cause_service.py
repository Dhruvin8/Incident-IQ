from app.core.llm import get_llm
from app.schemas.investigation import LLMRootCauseAnalysis

def is_negative_evidence(evidence: str) -> bool:
    normalized = evidence.strip().lower()

    negative_patterns = (
        "no ",
        "not ",
        "none ",
        "without ",
    )

    return (
        normalized.startswith(negative_patterns)
        or "not detected" in normalized
        or "no longer" in normalized
    )

def validate_evidence_provenance(
    result: LLMRootCauseAnalysis,
    available_evidence: list[str],
) -> None:
    allowed_evidence = set(available_evidence)

    for hypothesis in result.hypotheses:
        supporting = hypothesis.supporting_evidence

        if not supporting:
            raise ValueError(
                f"Hypothesis has no supporting evidence: "
                f"{hypothesis.title}"
            )

        for evidence in supporting:
            if evidence not in allowed_evidence:
                raise ValueError(
                    f"LLM returned unsupported evidence: {evidence}"
                )

            if is_negative_evidence(evidence):
                raise ValueError(
                    f"Negative evidence cannot support a hypothesis: "
                    f"{evidence}"
                )

        for evidence in hypothesis.contradicting_evidence:
            if evidence not in allowed_evidence:
                raise ValueError(
                    f"LLM returned unsupported evidence: {evidence}"
                )

    for evidence in result.evidence_summary:
        if evidence not in allowed_evidence:
            raise ValueError(
                f"LLM returned unsupported evidence summary: {evidence}"
            )

def remove_unsupported_hypotheses(
    result: LLMRootCauseAnalysis,
) -> LLMRootCauseAnalysis:
    negative_markers = (
        "no ",
        "not detected",
        "none ",
        "without ",
        "absence of ",
    )

    supported_hypotheses = []

    for hypothesis in result.hypotheses:
        if not hypothesis.supporting_evidence:
            continue

        has_positive_support = all(
            not evidence.strip().lower().startswith(negative_markers)
            for evidence in hypothesis.supporting_evidence
        )

        if has_positive_support:
            supported_hypotheses.append(hypothesis)

    if not supported_hypotheses:
        return result.model_copy(
            update={
                "most_likely_cause": "Unknown — insufficient positive evidence.",
                "confidence_score": 0.0,
                "hypotheses": [],
                "reasoning": (
                    "The available evidence does not positively support "
                    "any root-cause hypothesis. The root cause remains unknown."
                ),
            }
        )

    return result.model_copy(
        update={"hypotheses": supported_hypotheses}
    )
    
    
def analyze_root_cause_with_llm(
    log_findings: list[str],
    metric_findings: list[str],
    deployment_findings: list[str],
) -> LLMRootCauseAnalysis:

    evidence = {
        "logs": log_findings,
        "metrics": metric_findings,
        "deployments": deployment_findings,
    }

    llm = get_llm().with_structured_output(
        LLMRootCauseAnalysis
    )

    messages = [
        (
            "system",
            """

                You are an experienced Site Reliability Engineer
                performing evidence-based production incident analysis.

                Analyze the supplied evidence and identify possible
                root causes.

                STRICT EVIDENCE RULES:

                1. Use only the supplied evidence.
                2. Never invent events, system behavior, or relationships.
                3. A successful deployment does NOT prove that the
                deployment was harmless.
                4. A deployment occurring before an incident establishes
                temporal correlation, not causation.
                5. Do not assume database failures caused application errors
                unless the evidence supports that relationship.
                6. Distinguish observed facts from hypotheses.
                7. Include contradicting evidence when available.
                8. Do not invent contradicting evidence when none exists.
                9. Confidence scores must be between 0 and 1.
                10. Lower confidence when evidence is incomplete.
                11. If evidence is insufficient, explicitly state that.
                12. Rank hypotheses by confidence.
                13. Negative evidence must never be presented as positive supporting evidence.
                14. "No deployment detected" does not support a deployment-related root cause.
                15. "No errors detected" does not support an application-error root cause.
                16. "No degraded metrics detected" does not support an infrastructure-failure root cause.
                17. Do not generate a causal hypothesis unless at least one supplied
                    observation positively supports it.
                18. If evidence only rules out possibilities or is inconclusive,
                    return no unsupported causal hypothesis and state that the
                    root cause is unknown.
                19. Hypothesis titles must express uncertainty. Do not use definitive
                    wording such as "X caused the incident" unless causality is established.
                Return a structured response matching the requested schema.
            """,
        ),
        (
            "human",
            f"""
            Analyze the following production incident evidence:

            {evidence}
            """,
        ),
    ]

    result = llm.invoke(messages)

    available_evidence = (
        log_findings
        + metric_findings
        + deployment_findings
    )

    validate_evidence_provenance(
        result,
        available_evidence,
    )

    result = remove_unsupported_hypotheses(result)

    return result