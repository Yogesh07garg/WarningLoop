# Local rehearsal recovery

## Household and volunteer actions
The service worker caches the application shell and versioned frontend assets. The API is network only. Role-specific synthetic snapshots and pending responses live in IndexedDB. A submitted receipt, help request or volunteer outcome is pending until the API confirms it. The browser takes a Web Lock, drains in key order and reuses the operation UUID and expected version. When the response is lost after commit the server returns the stored outcome on retry. A changed drill version produces a persistent conflict. Review current state, discard only the conflicted local copy after confirmation and re-enter a still-relevant action. Never clear site storage while work is pending. Browser eviction can destroy unsynced data. Log back into the same drill role after a local restart. No background delivery guarantee.

## Provider outbox
SQLite v4 adds alert_epoch and reply_actions to the v3 outbox, drill, operations and bindings. The local role selector cannot enqueue external sends. No automatic delivery service is installed. backend/delivery.py requires an explicit approved enqueue for a single consenting test destination and separate authorization for deliver_once. WhatsApp session expiry and consent deadline must be supplied by a trusted operator. Each message is marked DRILL ONLY and offers receipt, blanket request and welfare check actions for the first synthetic household. Each button has a distinct 15-minute binding to the drill revision. Reset invalidates it, routine edits do not. At most three attempts are made for connection establishment errors. Ambiguous read failures are never retried automatically.

Check GET /api/v1/delivery as coordinator for counts without recipient details. SENDING claims over 120 seconds old can be moved to UNKNOWN with backend.delivery.recover using server time. This recovery function must be invoked by an operator or worker. An ambiguous outcome requires manual reconciliation with provider records. Never replay blindly. SENT_TO_PROVIDER indicates acceptance only. Signed WhatsApp delivery or read events update channel state only. Only a current bound recipient button can acknowledge receipt. A stale binding, forged signature or wrong actor must fail. Authentication material and sender configuration must remain outside Git. Do not expose the local role selector through a public tunnel.

## Rehearsal
Run the following from the project root on Windows. No provider credentials are required.
~~~powershell
.venv\Scripts\python -m pytest -p no:cacheprovider -q tests/test_delivery.py tests/test_providers.py
.venv\Scripts\python -m tests.browser
~~~
The first suite uses fixture transports and a child process that exits with code 27 after a durable claim. The second uses a temporary SQLite database and desktop Edge. It needs the verified OSM and JRC files referenced by backend/roads.py and backend/hazard.py. Public distribution of the raster remains blocked. No real delivery or Android validation follows from these checks.

## Mixed queue · operator only after approval

Verify temporary identity, Mumbai, table and DLQ against the private stack manifest. Stop producers first. Receive a single message into restricted storage outside the checkout. Retain the receipt privately and never copy payloads into logs. Run python -m scripts.review_dead PRIVATE_FILE against that AWS CLI JSON result. Only a current table stream ARN, matching drill keys and durable insertion or queued job qualify. Quarantine malformed, expired, ambiguous, transformed or stale events for inspection. Check the redacted correlation against the affected operation or job before a separate operator approves python -m scripts.review_dead PRIVATE_FILE --approve REVIEW_HASH. Never bulk redrive. An audit must match the durable version. A planning recovery consumes a normal recovery attempt and still needs worker completion and coordinator review. Verify the resulting audit or job before separately deleting only that receipt with a current handle. No automatic deletion. Review hashes bind the record, they confer no IAM permission.

Local run dlq36 · DynamoDB Local audit 61b53085-db1d-4005-af00-c6d4487ed459. python -m tests.cloud_local confirmed one audit after duplicate replay, rejected wrong source and bad approval, requeued one due job and denied a second replay. Actual Pipe failure envelopes and permissions remain unverified.
