# WarningLoop interview practice

Start with a trace on paper. Follow one household request from frontend/src/main.tsx through offline.ts to backend/main.py. Repeat through backend/cloud.py and channel.py. At each write, mark the actor, revision, unique key, side effects and recovery path. Then answer the questions without reading the prompts after each question mark.

## Product and safety

1. Can a household be counted as reached while still unresolved? Trace ack, contact, help and fulfilled in the household row.
2. What would make a coordinator distrust a coverage percentage? Define its numerator, denominator, source age and group filters.
3. Why can a well-formed CAP update be unsafe to activate? Explain unresolved references, effective time, cancellation and sender identity.
4. How do two administrative areas with the same numeric code differ? Follow the namespace comparison in alerts.targets.
5. How could a translation reverse the meaning of a warning? Design a review that catches negation, place, cutoff time and units.

## Allocation

6. Why does the solver choose candidate tours? Describe the search space excluded by candidate generation and why optimality claims must be limited.
7. Where can an apparently feasible route fail? Replay a directed edge, service duration, deadline and return trip in allocation.validate.
8. Why preserve a frozen prefix? Walk through a volunteer partway down a one-way edge when that edge closes.
9. What happens if the optimization budget is zero? Identify the fallback and its independent check.
10. How can fewer worker switches hide worse service? Compare dropped tasks and travel across all 18 pairs in TRIALS.md. Include the regression.

## Consistency and recovery

11. Why does a retry after a lost response need both an idempotency key and a revision? Explain why replay lookup precedes conflict rejection.
12. How does a worker crash differ from a cancelled job? Compare lease expiry with token replacement and publication conditions.
13. Why stage immutable pages before switching the pointer? Describe a crash between page writes, then discuss orphan retention.
14. What if a queue message never arrives? Trace the stream filter, conditional recovery polls, their bounds and the closed-client gap.
15. Why can a stale volunteer report require human review while a dependent household request can advance? Compare the identities and preconditions in offline.ts.

## Security and operations

16. Why verify a WhatsApp signature before parsing the body? Explain byte fidelity and the separate recipient and button checks.
17. What happens when a delivery status arrives before the outbound HTTP response? Explain pending_status and why a receipt cannot be inferred.
18. Why stop automatic retries after a read timeout? Compare uncertainty after transmission with a failed connection.
19. What can remain after GPS visibility ends? Discuss server timestamps, delayed TTL, stream copies and device caches.
20. Why can a cheap rehearsal exceed a personal spending limit? Account for retries, traffic, transaction tax, exchange rate and credit eligibility.
21. What would convince you the hosted path works? Require a real signed login, correlated job, queue processing, conditional result, browser update and redacted audit.
22. What evidence supports the Telegram claim? Separate participant confirmation, hashed bindings and deterministic seeded-state comparison from the synthetic negative tests.

## Debugging exercises

Use temporary databases and synthetic records. Never run these exercises against the participant database.

1. In a new test, copy a valid leg and add one second to its travel time. Show where validation fails. Restore it, remove a directed edge from a mutable graph copy and repeat.
2. In tests/cloud_local.py pause after staging, cancel with a second caller and release the worker. Assert the old pointer remains and the result cannot be published.
3. Add a CAP fixture that is cancelled before its parent arrives. Replay both orders. Compare the source state with the persisted household copy and explain any discrepancy.
4. Extend the provider fixture with a delayed delivered status followed by a sent status. Verify the delivery state never regresses and acknowledgement stays false.
5. Add a third pending household operation to tests/browser.py. Interrupt the middle response after commit and show exactly one effect per key. Repeat with a revoked volunteer and explain why automatic replay would be unsafe.

## Local AWS interview question

How can you tell persistence from a warm in-memory result? In SAM44 two distinct Lambda containers shared a disposable DynamoDB Local instance. The second read revision 8, checked the household receipt and open help, then replayed the closed-road proposal through the independent validator. Duplicate messages shared a job ID. An expired lease allowed takeover while the revision check fenced stale work. The harness supplied role identities and stream envelopes. Actual Cognito, Pipes, SQS delivery and IAM boundaries need separate evidence.
