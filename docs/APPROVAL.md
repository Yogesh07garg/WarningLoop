# Mumbai review sheet · hold deployment

Current participant decision, 18 December. Target below ₹50 personal spend, ₹100 contingency, intended promotional credits at most $10. No guaranteed cap. Prefer a short supervised Mumbai session. Review residual exposure including alarms, taxes, credit eligibility, availability and teardown before separate explicit authorization. Earlier hard-cap or sandbox-only language in historical notes is superseded. No AWS changes approved. Do not use these commands until scope, account, dates and exact resources are approved. No deployment, emergency stop or teardown command below has been exercised in AWS.

## Proposed inventory

|Location|Quantity and settings|
|---|---|
|ap-south-1|One Cognito pool, domain and public PKCE client. Up to four distinct subjects, one per role. Admin creation only.|
|ap-south-1|One HTTP API, default stage, Lambda integration, JWT authorizer, invoke permission. 14 authenticated routes. Three optional provider routes disabled by default. Rate 3/s with burst 6.|
|ap-south-1|Four x86 image functions, shared concurrency, 1024 MiB each. API, maintenance and audit worker 25 seconds, planner 90 seconds. Four log groups, three-day retention.|
|ap-south-1|One encrypted on-demand DynamoDB table, NEW_IMAGE stream, TTL on expires, configured ceilings 40 read and 128 write units. Operator sweep implemented and emulator tested. Maintenance role and disabled timer configured.|
|ap-south-1|Two stream Pipes, two Lambda queue mappings, two encrypted one-day standard queues and one shared four-day DLQ. Audit batch 5, visibility 180 s. Planner batch 1, visibility 540 s. Both mappings use partial failure responses, concurrency two, three receives. One DLQ alarm, two regional Lambda alarms. One disabled two-minute EventBridge rule and Lambda target. Verify a monitored destination before enabling.|
|ap-south-1|One private S3 site bucket, public access block and origin policy. Existing private ECR repository required, pinned digest and rollback digest. Optional Standard SecureStrings for three inbound credentials, no outbound Lambda grants.|
|Global|One CloudFront distribution and origin access control. Five execution roles with inline policies. Optional publisher and promoter roles with two policies and separate GitHub environment trust. Existing GitHub OIDC provider required.|

Separate infra/bootstrap configuration defines immutable ECR and TLS-only private versioned state storage with destroy protection. GitHub provider creation defaults off. Verify existing ownership before choosing creation. Bootstrap state itself needs a private encrypted operator location. Before application init configure a private S3 backend with encrypt and use_lockfile true, Mumbai region, expected owner and separate drill key. Limit deletion to the lock file. Do not run application apply against default local state. Neither configuration creates users, budgets, secret values or GitHub protection. Review all state versions for retention at teardown. Destroy protection requires separate reviewed removal after migration or approved final disposal. No custom domain, NAT, SMS, paid AI or customer-managed key in this model.

## Gate33 decision · HOLD

Participant console report, December 17. Student Rewards $10 unused through November 30 2027. Estimated bill zero. Treat as PAYG because the missing plan record proves no protection. Mumbai Lambda applied quota 10, observed use zero. No increase requested. [Reservation floor](https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html) rules out the former six reservations. [SQS mapping limits](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html) allow two per standard mapping without provisioned mode. Four queue invocations plus one normal tick leave five nominal slots. Other functions, delayed retries or simultaneous requests can consume them. No guaranteed API priority. Monitor regional peak >=8 or any throttle each minute. Pause background sources first on pressure. Test real saturation, backoff, redelivery, alarm routing and ack latency before demonstration.

Use a fresh table. One tick every two minutes, 120 admitted ticks lifetime, 100 jobs maximum, eight pages swept per tick. Disable explicitly at shutdown even after exhaustion. Audit attempts limited to 12,000 after parsing. Failed items can reach DLQ. No counter stops incoming charges. Keep timers off until approved.

Proposed supervised two hours only if judging allows. Start teardown at the two-hour mark or earlier on pressure. Continue monitoring until removal and delayed billing verification. scripts/cost.py gate33 includes both digests, extra state versions, locks, three alarms, retries, maintenance and $0.10 combined setup and notification contingency. IAM, OIDC and local operator assumed no incremental charge. No paid CI or budget actions. Use prior Mumbai prices, illustrative INR 100/USD plus 5% payment buffer and 18% GST on gross. Assume reported listed products eligible subject to invoice. [EventBridge pricing](https://aws.amazon.com/eventbridge/pricing/) separates Pipes requests and Scheduler invocations. Neither credit entitlement follows from CloudWatch Events alone. No Scheduler resource. Treat modeled event charges and contingency as uncovered.

|Scenario|Pretax USD|INR with assumed credits|INR without credits|
|---|---:|---:|---:|
|2 hours, 4k calls, 20 jobs, 60 ticks, one storage day|0.9679|29.39|119.92|
|4 days, 20k calls, 100 jobs, 120 ticks|1.7027|43.28|210.97|

These exclude uncontrolled ingress, excess storage tail and unrelated spending. Assess possible cash overruns against the ₹100 contingency and review residual exposure before deciding. No authorization to accept overruns.

## Gate32 decision · HOLD

The inventory above describes configuration only. No account inventory, paid bootstrap or permission to deploy exists. Do not request apply until the following checks are resolved. The earlier cost table below is historical.

|Scenario|USD pretax|Tax only INR|Uncovered INR|
|---|---:|---:|---:|
|4 days, 4,000 calls, 20 jobs|0.6014|9.74|63.87|
|Idle tabs, 200 calls plus fixed allowances|0.5170|8.38|54.90|
|4 days, full API and job allowances|0.9521|15.42|101.11|
|4 days, full retry sensitivity|1.4954|24.23|158.81|
|30 days, full retry sensitivity|2.1174|34.30|224.87|
|Repeated reloads over 4 days|3.5596|57.67|378.03|
|10 million extra billable gateway calls|11.9954|194.33|1273.91|
|3-day shutdown tail with baseline reserves|0.4898|7.94|52.02|

Reproduce with scripts/cost.py using the prior regional rates, illustrative ₹90/USD and 18% tax. Fees extra. These sensitivities retain baseline storage, logs, user, transfer and other allowances even when idle. The shutdown tail is a separate reserve, not an observed bill. The abuse example assumes billable traffic and excludes extra Lambda work on those ten million calls. A denial that reaches Lambda can cost more. Verify actual prices, credit eligibility and invoice treatment privately. State versions, bootstrap requests, budget notifications, scheduled work, extra alarms, recovery sweeps, stream payload chunks, CI minutes and any outbound provider charges remain unpriced. Reject any paid provider. No account-specific final quote.

A continuously refreshed trio plus one history feed generates 552,960 calls in four days before actions at 1.6/s. Three inboxes alone generate 518,400. The new browser pauses when hidden, offline, idle for two minutes or open for 15 minutes. A forgotten visible trio generates roughly 192 automatic requests before idle, plus sign-in and actions. An active 15-minute trio generates about 1,440 automatic calls before jobs. Reloads restart browser timers. The model adds one gateway preflight per request, counter writes, stream reads and 0.1 s per over-limit invocation. Check actual CORS caching, body sizes and duration on the approved origin.

DynamoDB conditional counters per table reserve 19,000 regular entries, 500 household ack/help entries, 400 callbacks, 100 DELETE entries, 100 job admissions including automatic replans, 100 previews and 12 operator send attempts. No automatic reset. Conflicts and crashes can consume allowance. Planner retries are separately bounded at three claims. Counters cannot cap queue deliveries, rejected requests, Cognito, CloudFront, storage or traffic before handler execution. Exhaustion can interrupt synchronization. Stop early and preserve outstanding work. A throttle, alarm or budget cannot enforce ₹50. Review residual personal liability and credit use before authorization.

## Prerequisite and containment sequence

1. Verify exact account, Mumbai region, concurrent background traffic at launch, two stream consumers, queue mappings, Pipes, ECR image size, Cognito, API and CloudFront quotas. Check both account settings and service quotas. No account credentials were used here.
2. Before any paid step, price and authorize a dedicated immutable private warningloop-drill ECR repository retaining only approved current and rollback digests. Use a separate private versioned encrypted Mumbai state bucket with public access blocked and S3 lockfile support. Configure the backend before init. Scope the operator to that state key and its lock. Do not include this bucket in application destroy. Validate GitHub OIDC provider ownership or separately approve creation. Protect main, drill and drill-backend, with reviewers and no bypass.
3. Confirm monitored budget and DLQ destinations and test delivery. Stage access closed. Create four distinct admin-created Cognito identities without automatic invitations after approval. Bind verified subject IDs and check wrong-role denial before opening. Review callback parameter ARNs in parameters.tf. Outbound is a private operator path only. No Lambda receives outbound tokens. Before enabling it require a distinct temporary operator role, exact parameter ARNs and no history, recursive reads or wildcard decrypt. Rotate at provider, update private value, verify and revoke previous credential. No live provider authorized.
4. Define an approved source cadence and recovery owner before enabling scheduled ingestion. Current preview is coordinator initiated. Add bounded scheduled reconciliation of lost jobs, page reclamation and stale source alarms with separate permissions and pricing. Validate replay in isolation. Route OP# to audit and JOB# to planner only after checking table, drill, event type, key, age and current token. Quarantine unknown envelopes including Pipe failures without a recoverable image. Never bulk redrive the shared DLQ.
5. For incident response after separate authorization, compare STS account and every resource ARN or ID to the approved private manifest and state. Stop if any mismatch, unknown ownership or failed command. Close browser tabs, freeze CI, disable the identified API endpoint and redeploy its stage, verify denial, unsubscribe webhooks and revoke provider credentials. Stop both Pipes and disable both mapping UUIDs. Disable the maintenance rule. Where supported set concurrency zero for all four functions, verify in-flight completions and disable the exact distribution. Keep messages isolated until reconciliation. Track storage, DNS propagation, cached clients, logs and distribution charges. Restore only through an approved plan and smoke. The examples below are incomplete operator notes, never an unattended script. Require exact reviewed object keys and owner checks in place of recursive deletion.

## Historical exposure

Run python scripts/cost.py. [Regional price inputs and assumptions](MUMBAI.md) apply. These are cumulative USD scenarios using provisional limits. The retry column changes planner and audit duration and attempts only. It does not bound a sustained attack.

|Duration|Expected pretax|Retry sensitivity pretax|Illustrative tax only at ₹85 / ₹90 / ₹95 per USD on retry case|
|---|---:|---:|---|
|4 days|0.912181|1.455488|₹22.27 / ₹23.58 / ₹24.89|
|30 days|1.474231|2.017538|₹30.87 / ₹32.68 / ₹34.50|
|60 days stress|12.348471|Rejected|Exceeds $10 before tax|

Expected four-day and thirty-day counts each include 20,000 HTTP calls at 0.5 s, 100 planning jobs at 45 s and 4,000 audit invocations at 0.5 s. Retry sensitivity uses 300 planner invocations at 90 s and 12,000 audit invocations at 1 s. Storage, traffic, event, KMS and poll counts remain as in the [model](../scripts/cost.py). These are assumptions, not enforced quotas. Three open dashboards at two-second polling alone consume 20,000 calls in about 3.7 hours. Unchanged authenticated inbox tags save page reads, not HTTP calls. Check preflight, login, source, street, notification and job traffic separately.

At ₹90/USD and 18% tax, four-day retry exposure without credits is ₹154.57. With all pretax consumption covered the estimate is ₹23.58. Apply the actual FX rate to uncovered usage plus all applicable taxes, then add card and conversion charges. The [promotional terms](https://aws.amazon.com/awscredits/) exclude transaction taxes. Confirm the [billing entity and tax treatment](https://aws.amazon.com/tax-help/india/). No eligibility is assumed for any individual charge until verified.

Privately check Billing → Credits for unused balance, eligible products and expiry through the last charge. Confirm invoice entity, currency and payment fees. Reserve separate debugging and judging allowances. Compare modeled and residual exposure against the updated targets above. The $2 target is a preference. Budget alerts can arrive late. Missing cumulative controls, unknown credit coverage, missing source/licence review and untested teardown keep the gate closed.

## Release and incident procedure

Require branch and environment protection for drill and drill-backend, exact repository OIDC subject, STS audience and temporary credentials. Confirm an intentional failing check blocks deployment. Review a saved private plan, deploy only its approved digest, replan for drift, exercise an actual signed-role denial and a synthetic household-to-worker trace. Prove a controlled failure, DLQ observation and recovery. Keep prior site artifacts and image digest. Restore the prior signed site artifact and promote the prior digest if the smoke fails. Recheck browser, API and queue health before reopening. See [rotation procedure](MUMBAI.md).

For emergency containment disable GitHub environments, remove provider subscriptions and revoke credentials. In an approved operator session verify the account and project state first. These PowerShell examples target only this stack. Stop on a command error. Concurrency zero prevents new invocations but incoming API requests, storage, CloudFront and polling can still cost money.

~~~powershell
$env:AWS_DEFAULT_REGION = 'ap-south-1'
$env:AWS_STS_REGIONAL_ENDPOINTS = 'regional'
aws sts get-caller-identity
terraform -chdir=infra state list
aws events disable-rule --name warningloop-drill-maintenance
if ($LASTEXITCODE) { throw 'Verify timer shutdown' }
foreach ($name in 'warningloop-drill-maintenance','warningloop-drill-api','warningloop-drill-planner','warningloop-drill-worker') {
  aws lambda put-function-concurrency --function-name $name --reserved-concurrent-executions 0
  if ($LASTEXITCODE) { throw 'Stop and verify function scope' }
}
foreach ($pipe in 'warningloop-drill-planning','warningloop-drill-audit') {
  aws pipes stop-pipe --name $pipe
  if ($LASTEXITCODE) { throw 'Verify pipe state' }
}
~~~

## Teardown after separate approval

Confirm availability obligations and the exact account again. Freeze writes and review pending deliveries and DLQ before destroying evidence. Save only redacted run IDs. Use the same private state and variable inputs as deployment. Check that the saved destroy plan contains only the approved stack. Never delete a shared OIDC provider, repository, state backend or unrelated images.

~~~powershell
terraform -chdir=infra plan -destroy -var-file=$PrivateInputs -out=$PrivateDestroyPlan
terraform -chdir=infra show $PrivateDestroyPlan
terraform -chdir=infra state show aws_s3_bucket.site
aws s3api list-object-versions --bucket $ApprovedSiteBucket
aws s3 ls "s3://$ApprovedSiteBucket/" --recursive
~~~

Only for the reviewed, unversioned site bucket, after matching the exact name to state and reviewing all keys, run the following. Stop if versioning, additional objects or a shared owner are discovered. Keep the plan outside Git.

~~~powershell
aws s3api list-objects-v2 --bucket $ApprovedSiteBucket --expected-bucket-owner $ApprovedAccount
terraform -chdir=infra apply $PrivateDestroyPlan
terraform -chdir=infra state list
~~~

For separately approved external assets, set the arrays to individually reviewed identifiers from the creation inventory. An empty inventory requires no action. Check ECR failures in the response even on exit code zero. A dedicated empty repository may be deleted only if its creation was in scope.

~~~powershell
foreach ($digest in $ApprovedImageDigests) {
  aws ecr batch-delete-image --repository-name $ApprovedRepository --image-ids "imageDigest=$digest"
}
foreach ($parameter in $ApprovedParameterNames) {
  aws ssm delete-parameter --name $parameter
}
aws ecr list-images --repository-name $ApprovedRepository
aws ecr delete-repository --repository-name $ApprovedDedicatedEmptyRepository
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=WarningLoop
aws lambda list-functions --query "Functions[?starts_with(FunctionName,'warningloop-drill-')].FunctionName"
aws sqs list-queues --queue-name-prefix warningloop-drill
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/warningloop-drill
aws dynamodb list-tables
aws pipes list-pipes --name-prefix warningloop-drill
aws cloudwatch describe-alarms --alarm-name-prefix warningloop-drill
aws apigatewayv2 get-apis
aws cognito-idp list-user-pools --max-results 60
aws cloudfront list-distributions
aws cloudfront list-origin-access-controls
aws s3api list-buckets
aws iam list-roles --query "Roles[?starts_with(RoleName,'warningloop-drill-')].RoleName"
aws ssm describe-parameters --parameter-filters Key=Name,Option=BeginsWith,Values=/warningloop-drill/
~~~

Compare IDs against the inventory. Access denied is not evidence of deletion. Verify empty Terraform state, expired distribution, revoked role trust, no continuing app traffic and absence of residual paid storage. Recheck Billing after processing delay. Record time, redacted identifiers, discrepancies and final invoices privately.

## Supervised profile · disabled until separately authorized

Set supervised_start to the approved UTC epoch only in private inputs. Use scheduled_source only after source permission. This reuses maintenance every two minutes, skips outside the two-hour window and respects source cooldown. No activation or send. A timer still invokes after the window until disabled. Neither the gateway nor storage automatically closes. enable_callback_parameters opens Telegram alone. Leave enable_optional_whatsapp false. Keep operator tokens off Lambda. The private scripts.telegram_operator entry requires separate consent and operator authorization, a verified temporary Mumbai session and only the exact telegram-token SecureString plus necessary drill table actions. No send required for this checkpoint.

At T+120 min or incident, follow ownership checks above. Freeze CI and inbound callbacks, disable the verified gateway endpoint and rule, stop both Pipes and mappings, then isolate functions and distribution. Use these additional commands only after matching each ID to private state, checking each exit status and stopping on error.

~~~powershell
aws apigatewayv2 update-api --api-id $ApprovedApi --disable-execute-api-endpoint --region ap-south-1
aws events disable-rule --name warningloop-drill-maintenance --region ap-south-1
foreach ($id in $ApprovedAuditMapping,$ApprovedPlannerMapping) {
  aws lambda update-event-source-mapping --uuid $id --no-enabled --region ap-south-1
  if ($LASTEXITCODE) { throw 'Verify mapping manually' }
  aws lambda get-event-source-mapping --uuid $id --query State --region ap-south-1
}
~~~

Wait for Disabled on both, verify gateway denial, then complete the containment and reviewed teardown above. If containment causes drift, generate and review a fresh destroy plan. Never apply the active profile to undo containment.
