# Code Review and Security

## Purpose
Review changes for correctness, security, reliability, scalability and maintainability.

## Checklist
- Requirement and definition of done met; no scope creep.
- Input validation, output encoding, auth checks, least privilege.
- Secrets, tokens, personal data and logs handled safely.
- Error handling, retries with bounds, timeouts, idempotency where needed.
- Database/vector queries scoped, metadata filters correct, no unbounded scans.
- Tests cover happy path, refusal/failure path and regression cases.
- Performance: candidate limits, token budget, latency and cost visible.
- Documentation and screenshots match actual behaviour.

## Output
Findings first by severity, with file/line references, evidence, fix suggestion and residual risk. Do not approve deployment with unresolved critical/high findings.
