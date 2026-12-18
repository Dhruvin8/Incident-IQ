# Payment Service Troubleshooting Runbook

## Symptoms

Use this runbook when payment requests fail, payment API latency rises, HTTP 5xx responses increase, or transaction processing becomes unavailable.

## Initial triage

1. Confirm the affected service and incident time window.
2. Review application logs for exception traces, database timeouts, connection-pool exhaustion, and downstream payment-provider errors.
3. Compare request latency, error rate, CPU, memory, and database connection usage against the service baseline.
4. Check whether a production deployment occurred before the incident. Timing is a correlation signal, not proof of causation.

## Database connection timeouts

1. Inspect active and idle database connections.
2. Compare pool usage with the configured pool maximum.
3. Review database latency and connection timeout logs.
4. Check database availability and network connectivity from the payment service.
5. Do not increase pool limits without checking database capacity and connection limits.

## Elevated HTTP 5xx responses

1. Group errors by endpoint and exception type.
2. Inspect stack traces around the first observed failure.
3. Verify downstream dependencies and payment-provider health.
4. Compare application error rates before and after relevant changes.
5. Escalate if payment state consistency or duplicate transaction risk is uncertain.

## High resource utilization

1. Compare current CPU and memory with recent service baselines.
2. Identify high-volume requests, expensive database queries, and memory growth.
3. Check whether resource pressure is isolated to one service instance or service-wide.
4. Scale only after confirming capacity and reviewing cost and dependency constraints.

## Deployment investigation

1. Identify successful and failed production deployments in the incident window.
2. Compare service health before and after each deployment.
3. Review change details, configuration changes, and dependency updates.
4. Consider rollback only through the organization's approved change process and after validating rollback safety.

## Recovery verification

1. Confirm error rate and latency return to acceptable baselines.
2. Confirm payment processing and reconciliation are healthy.
3. Monitor for recurring exceptions and delayed transactions.
4. Record before-and-after metrics and the final remediation outcome.

## Safety notes

- Never expose payment credentials, tokens, or customer payment data in logs or runbooks.
- Do not run destructive database commands during triage.
- Any production change, rollback, scaling action, or data repair requires an authorized human operator.
