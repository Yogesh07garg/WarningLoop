# Mumbai review sheet · hold deployment

No AWS changes approved. Do not use these commands until scope, account, dates and exact resources are approved. No deployment, emergency stop or teardown command below has been exercised in AWS.

## Proposed inventory

|Location|Quantity and settings|
|---|---|
|ap-south-1|One Cognito pool, domain and public PKCE client. Up to four distinct subjects, one per role. Admin creation only.|
|ap-south-1|One HTTP API, default stage, Lambda integration, JWT authorizer, invoke permission. 14 authenticated routes. Three optional provider routes disabled by default. Rate 3/s with burst 6.|
|ap-south-1|Three x86 image functions, 1024 MiB each, two reserved executions each. API and audit worker 25 seconds, planner 90 seconds. Three log groups, three-day retention.|
|ap-south-1|One encrypted on-demand DynamoDB table, NEW_IMAGE stream, TTL on expires, configured ceilings 40 read and 128 write units. Immutable snapshot pages currently persist until cleanup.|
|ap-south-1|Two stream Pipes, two Lambda queue mappings, two encrypted one-day standard queues and one shared four-day DLQ. Audit batch 5, visibility 180 s. Planner batch 1, visibility 540 s. Both mappings use partial failure responses, concurrency two, three receives. One DLQ alarm. Verify a monitored destination before enabling.|
|ap-south-1|One private S3 site bucket, public access block and origin policy. Existing private ECR repository required, pinned digest and rollback digest. Optional Standard SecureStrings for three inbound credentials, no outbound Lambda grants.|
|Global|One CloudFront distribution and origin access control. Four execution roles with inline policies. Optional publisher and promoter roles with two policies and separate GitHub environment trust. Existing GitHub OIDC provider required.|

Terraform does not bootstrap ECR, state storage, user accounts, a budget, secret values or GitHub protection. A private state and locking decision is outstanding. No custom domain, NAT, SMS, paid AI or customer-managed key in this model.

## Revised exposure

Run python scripts/cost.py. [Regional price inputs and assumptions](MUMBAI.md) apply. These are cumulative USD scenarios using provisional limits. The retry column changes planner and audit duration and attempts only. It does not bound a sustained attack.

|Duration|Expected pretax|Retry sensitivity pretax|Illustrative tax only at ₹85 / ₹90 / ₹95 per USD on retry case|
|---|---:|---:|---|
|4 days|0.912181|1.455488|₹22.27 / ₹23.58 / ₹24.89|
|30 days|1.474231|2.017538|₹30.87 / ₹32.68 / ₹34.50|
|60 days stress|12.348471|Rejected|Exceeds $10 before tax|

Expected four-day and thirty-day counts each include 20,000 HTTP calls at 0.5 s, 100 planning jobs at 45 s and 4,000 audit invocations at 0.5 s. Retry sensitivity uses 300 planner invocations at 90 s and 12,000 audit invocations at 1 s. Storage, traffic, event, KMS and poll counts remain as in the [model](../scripts/cost.py). These are assumptions, not enforced quotas. Three open dashboards at two-second polling alone consume 20,000 calls in about 3.7 hours. Unchanged authenticated inbox tags save page reads, not HTTP calls. Check preflight, login, source, street, notification and job traffic separately.

At ₹90/USD and 18% tax, four-day retry exposure without credits is ₹154.57. With all pretax consumption covered the estimate is ₹23.58. Apply the actual FX rate to uncovered usage plus all applicable taxes, then add card and conversion charges. The [promotional terms](https://aws.amazon.com/awscredits/) exclude transaction taxes. Confirm the [billing entity and tax treatment](https://aws.amazon.com/tax-help/india/). No eligibility is assumed for any individual charge until verified.

Privately check Billing → Credits for unused balance, eligible products and expiry through the last charge. Confirm invoice entity, currency and payment fees. Reserve separate debugging and judging allowances. Reject any plan that could exceed $10 credit or ₹50 total personal cost. The $2 target is a preference. Budget alerts can arrive late. Missing cumulative controls, unknown credit coverage, missing source/licence review and untested teardown keep the gate closed.

## Release and incident procedure

Require branch and environment protection for drill and drill-backend, exact repository OIDC subject, STS audience and temporary credentials. Confirm an intentional failing check blocks deployment. Review a saved private plan, deploy only its approved digest, replan for drift, exercise an actual signed-role denial and a synthetic household-to-worker trace. Prove a controlled failure, DLQ observation and recovery. Keep prior site artifacts and image digest. Restore the prior signed site artifact and promote the prior digest if the smoke fails. Recheck browser, API and queue health before reopening. See [rotation procedure](MUMBAI.md).

For emergency containment disable GitHub environments, remove provider subscriptions and revoke credentials. In an approved operator session verify the account and project state first. These PowerShell examples target only this stack. Stop on a command error. Concurrency zero prevents new invocations but incoming API requests, storage, CloudFront and polling can still cost money.

~~~powershell
$env:AWS_DEFAULT_REGION = 'ap-south-1'
$env:AWS_STS_REGIONAL_ENDPOINTS = 'regional'
aws sts get-caller-identity
terraform -chdir=infra state list
foreach ($name in 'warningloop-drill-api','warningloop-drill-planner','warningloop-drill-worker') {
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
aws s3 rm "s3://$ApprovedSiteBucket/" --recursive --dryrun
aws s3 rm "s3://$ApprovedSiteBucket/" --recursive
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
