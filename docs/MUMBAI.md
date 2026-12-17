# Mumbai deployment gate

Use [the revised review and teardown sheet](APPROVAL.md) for current estimates. Earlier amounts below omit the audit worker. They remain here as historical evidence.

**Blocked pending explicit approval.** Cap AWS credit use at $10. Prefer $2 and zero personal spend. Total personal charges including taxes, fees and conversion must stay within ₹50. No provisioning, purchases or paid services authorized. Reject stress. Four, thirty and sixty days are sensitivities only. Check the private submission form for required availability and agree a teardown date before deployment.

Verify eligibility by service, expiry through judging, unused balance, invoice entity, GST, effective INR conversion and fees privately. At hypothetical ₹90/USD with fully eligible pretax usage and 18% uncovered tax, the four-day and thirty-day estimates imply ₹14.22 and ₹23.33. $2.12 would mean ₹34.34 before fees. Uncovered charges can invalidate all three. Require a bounded access window, enforced cumulative usage limits and separate debugging and judging reserves before approval. Throttles alone permit sustained load. No billing alert guarantees a cutoff.

Planner IAM uses table GetItem and PutItem, queue receive/delete/attributes and own log stream writes. Pipe reads the table stream and sends to encrypted SQS and DLQ. Job INSERT is the outbox. Batch one, concurrency two, 90 s runtime, 100 s lease, 540 s visibility, three receives and 1800 s deadline checked at read and publication. Keep jobs seven days and DLQ four days. After interruption check status and current revision before manual redrive. Expired jobs require fresh submission. No automatic cleanup of orphan pages yet. Validate stream consumer limits, payload sizes, account concurrency quota and alarm notification before rollout.

Participant decision on 17 December supersedes Virginia and the old $1.759 scenario. No resources approved. All regional components, both buckets and any future state bootstrap, ECR digest and secrets must use ap-south-1. No remote state backend currently exists. Use regional STS. IAM and CloudFront are global. Keep the default CloudFront hostname and certificate. A custom CloudFront viewer certificate in ACM requires Northern Virginia and separate approval. Do not request it. Check the image registry region and Cognito issuer before release.

    Global CloudFront (OAC) -> Mumbai private S3 site
    Browser -> Mumbai Cognito -> HTTP API -> Lambda image from Mumbai ECR
    Lambda -> DynamoDB + stream -> EventBridge Pipe -> SQS -> Lambda
                                                       -> DLQ + alarm
    Global IAM / OIDC -> scoped site publish role

The template now includes a separate planner queue and worker. Outstanding work includes protected callback integration, private versioned state bucket with locking, provider send permissions and a licensed graph in the image. Review immutable digests and saved plans, authorize separately, then verify drift, JWT rejection, redrive, recovery and rollback. Manual frontend publication and backend digest promotion require separate protected environments. No hosted parity or release claim.

## USD planning model

Run .venv\Scripts\python scripts/cost.py. AWS public [regional price lists](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-the-aws-price-list-bulk-api.html) checked Dec 17 for ap-south-1 and global CloudFront India. See script for precise rates and units. [India edge transfer](https://aws.amazon.com/blogs/networking-and-content-delivery/implementing-granular-cost-analysis-for-multi-tenant-cloudfront-distributions/) uses $0.109/GB. Before free tiers and credits. The [official rules](https://www.wemakedevs.org/aws/winter/rules) and [event page](https://www.wemakedevs.org/aws/winter) checked on 17 Dec describe recorded judging. No mandatory 30 or 60 day application uptime was found. Keep repository and video accessible. Confirm any additional submission-form conditions before teardown.

|Workload|30-day sensitivity|60-day stress|
|---|---:|---:|
|HTTP calls, each also 0.5 s Lambda at 1 GiB|20000|200000|
|Planning runs, including startup margin assumption|100 x 45 s x 1 GiB|500 x 90 s x 2 GiB|
|ECR GB including rollback and embedded graph|2.8|5.6|
|DynamoDB WRU / RRU after doubling transactional units, 0.1 GB retained|100k / 200k|1M / 2M|
|Stream reads, conservatively charged|100k|1M|
|Standard SQS operations including idle polls, retries and DLQ|600k|3M|
|Pipe and custom event chunks each|4k|50k|
|Logs GB plus one standard alarm|0.1|2|
|Cognito Essentials user months|4|40|
|India CDN / API outbound GB|1 / 0.5|10 / 5|
|Total before tax|1.4401|11.9218|
|With illustrative 18% reserve|1.6993|14.0677|

S3 includes 0.25 GB site, graph staging and versioned state combined, 1000 writes and one read per HTTP call. Same-region graph in image, no public graph downloads. One HTTPS viewer request and one KMS decryption per HTTP call plus ten encrypted writes are modeled. Recurring exposure includes alarm, polling, logs, retained objects, images and table. No NAT gateway, custom domain, SMS, paid plans or provisioned concurrency modeled. Stress assumes doubling worker memory and using the entire timeout. No Lambda duration measured. Costs can exceed both scenarios.

[Credit terms](https://aws.amazon.com/awscredits/) restrict eligible services and exclude taxes. Verify $10 balance, expiry and eligible services privately. [AWS India tax information](https://aws.amazon.com/tax-help/india/) applies according to invoice details. Reserve is illustrative. Zero out-of-pocket cannot be guaranteed. No provisioning authorization.

## Recommended rehearsal envelope

Four days including recording, 20k HTTP calls, 100 planning runs of 45 s at 1 GiB and 100k queue operations. Other counts match the 30-day column with storage and alarm prorated. Estimated $0.8780 plus $0.1580 illustrative tax reserve. A 30-day idle scenario with 600k empty polls, retained storage and alarm alone costs about $0.655 before log ingestion or account-specific allowances. The 60-day stress scenario exceeds reported credits before taxes. Actual request amplification and paid-tier settings require account review. Rate limits, retries and alarms cannot guarantee a cap.

[Standard Parameter Store at standard throughput](https://aws.amazon.com/systems-manager/pricing/) has no additional parameter or API charge. Mumbai awskms offer GAG46BCKTJNCPRCD retrieved 17 Dec quotes $0.03 per 10k symmetric requests. Assume no unused KMS free quota and no customer key. The old $1.21 excluded $0.06003 of potential KMS charges. [Default key limitations](https://docs.aws.amazon.com/systems-manager/latest/userguide/ps-restrict-decryption.html) require reviewing other principals including path and history grants. Do not use this configuration in a shared account with broad parameter readers. Stop for separate approval if stronger key isolation is required.

## Private operator checklist

- Region ap-south-1, AWS_STS_REGIONAL_ENDPOINTS regional, temporary scoped role, no root keys. Check service settings for Standard throughput, credits, billing entity, MFA and exact account. Never put values in Terraform, environment variables, commands, workflow inputs or artifacts. The callback policy defaults off. The API role can read only meta-verify, meta-app and telegram-webhook under /warningloop-drill/ when enabled. The audit worker has no parameter rights. No send role is enabled.
- Only after separate approval, from a private interactive terminal run .venv\Scripts\python -m scripts.rotate. Use an operator role restricted to ssm:PutParameter on the selected exact ARN, no path enumeration. Use the matching suffix and an expiry no later than the provider expiry. The script enforces Standard SecureString, alias/aws/ssm and 4096 bytes. No credential was populated. On compromise pause the channel, revoke upstream, disable by blank rotation, drain or recycle warm processes and wait at least 30 seconds. Replace with fresh credentials and verify challenge/signature before resuming. Cache refresh fails closed. No automatic rotation.
- Inventory in infra includes one table and stream, audit and planning queues and one shared dead queue, two filtered Pipes, three Lambda functions with roles, policies and log groups, two mappings, one DLQ alarm, user pool/domain/client, HTTP API with JWT authorizer, integration, five routes, stage and invoke grant, private S3 site with access block and policy, global CloudFront distribution and OAC. Optional GitHub publisher and promoter each have one scoped policy. ECR, state bucket, existing OIDC provider and parameter values are external prerequisites. No public callback routes yet.
- Private plan only after approval. Bootstrap dedicated encrypted versioned Mumbai state with locking before shared operations. Use terraform -chdir=infra init -lockfile=readonly then terraform -chdir=infra plan -var-file=../.local/review.tfvars -out=../.local/review.tfplan and terraform -chdir=infra show ../.local/review.tfplan on the private console. Review additions, identity bindings, drift, data retention, public exposure and deletes. Never publish plans. A plan is not authorization to apply.
- Release only after main branch protections, approval reviewers and OIDC environment restrictions. Set drill-backend BACKEND_ROLE and APPROVED_IMAGE to reviewed Mumbai digest in warningloop-drill ECR, match Terraform image_uri and review code provenance. Manual backend dispatch checks revision IDs, updates planner, audit worker then API and invokes a denied-access smoke. On failure inspect all three functions and restore the last approved digest if automatic rollback is incomplete. Frontend dispatch uses drill. Preserve the prior build and republish its assets then shell on rollback. No signed release or hosted smoke verified.
- Emergency pause after authorization by disabling entry routes and both event source mappings, stopping both Pipes, setting concurrency to zero, revoking upstream credentials and restricting GitHub environments. Review outstanding operations and DLQ before any redrive. For authorized cleanup capture redacted evidence, revoke sessions and callbacks, review a private destroy plan and inventory, then verify resources, object versions, ECR images, retained logs, state, parameter history and delayed billing separately. Never remove shared IAM or identity infrastructure.

## jobs23 readiness amendment

Retain provisional 1024 MiB and 90 seconds for a single plan. The [local trials](../evidence/jobs23.md) do not establish Lambda tail latency. Batch one, no batching window, 540 s visibility meets [AWS Lambda guidance](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html). Three receives are below the recommended five. Review deadline, DLQ handling and cost together before increasing retries. A queued INSERT or a recovery MODIFY with queued phase feeds the planning Pipe. Coordinator job polling or pending inbox review conditionally writes at most two recovery events after 120 s and then 180 s, respecting live leases. A closed client cannot guarantee reconciliation. Inspect DLQ and current phase before recovery. Test the actual stream filter before release.

GET streets adds one request per map mount, no external tile service. Include that traffic in transfer caps. GPS uses two role slots in the existing table. Access expires by observed time. TTL deletion is asynchronous and stream images can retain cells. Do not use real fixes in a hosted rehearsal until retention, stream exposure and revocation have been reviewed.

Reran scripts/cost.py with unchanged envelope. Four days USD 0.87804715 and thirty days USD 1.44009715 before tax. Stress USD 11.921803 rejected. If all 100 budgeted 45-second jobs instead consume three full 90-second attempts, extra compute and requests alone add USD 0.375041. This excludes excess queue, log, storage, transfer and audit work. Preliminary only. Reconcile measured request sizes, audit worker time, retries, all alarms and free-credit eligibility before sign-off. No authorization requested.
