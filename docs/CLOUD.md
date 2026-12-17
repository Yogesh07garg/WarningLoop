# Deployment review · no resources provisioned

Illustrative US East (N. Virginia) four-day rehearsal in USD. The account region and credit eligibility have not been verified. These are planning assumptions before free allowances and tax, not a bill or a cap. Reprice before approval. Neither the $10 reported credits nor the $2 target authorizes spending.

|Component|Assumed usage and pricing model|USD|
|---|---|---:|
|[Lambda](https://aws.amazon.com/lambda/pricing/)|Two x86 functions at 1 GiB, 20,000 invocations total, 0.5 s mean, $0.0000166667/GB-s and $0.20/million requests|0.171|
|[API Gateway](https://aws.amazon.com/api-gateway/pricing/)|20,000 HTTP calls at assumed $1/million|0.020|
|[DynamoDB](https://aws.amazon.com/dynamodb/pricing/on-demand/)|Single table, 100,000 WRU at $0.625/million and 200,000 RRU at assumed $0.125/million. Includes transactional amplification in usage budget.|0.088|
|[ECR](https://aws.amazon.com/ecr/pricing/)|One private image budgeted at 0.5 GB for a month at $0.10/GB-month|0.050|
|[SQS](https://aws.amazon.com/sqs/pricing/) and [EventBridge](https://aws.amazon.com/eventbridge/pricing/)|Two queues including DLQ and one filtered Pipe. Allow 200,000 calls including polling plus 2,000 pipe operations. Reserve including streams.|0.120|
|[CloudWatch](https://aws.amazon.com/cloudwatch/pricing/)|Two log groups with three-day retention, 100 MB ingestion, one DLQ alarm. Planning reserve.|0.180|
|[S3](https://aws.amazon.com/s3/pricing/) and [CloudFront](https://aws.amazon.com/cloudfront/pricing/)|Private bucket, OAC, single distribution, 50 MB static objects and low request volume. Reserve includes up to 1 GB combined egress.|0.250|
|[Cognito](https://aws.amazon.com/cognito/pricing/)|Admin-created test identities only, at most four users, no SMS. Reserve.|0.100|
|**Total**|Target under $2 at this load only.|**0.979**|

Idle polling, retries, streams, metrics, large responses, cold starts, ECR storage, network transfer, DNS, tax, unsupported credits and continued hosting can increase cost. API throttling limits rate, not spend. CloudFront access is public to the static shell. Avoid leaving polling tabs open. Check available Lambda reserved concurrency, account quotas and DynamoDB throughput before any deployment. A billing alert is not a hard cap.

## Boundary and release sequence

- Terraform 1.15.9 and locked AWS provider. infra/main.tf, site.tf and service.tf define private S3 with CloudFront OAC, admin-only Cognito with authorization code client, HTTP API with JWT routes, narrowly scoped Lambda roles, DynamoDB with stream, EventBridge Pipe filtered to inserted operation keys, SQS, DLQ, worker and alarm. No NAT, EC2, custom domain, public IPv4 or permanent developer keys. An existing GitHub OIDC provider and private ECR repository with an approved digest are prerequisites. Remote encrypted state bootstrap remains pending.
- Local tests use an in-memory emulator. The hosted handler is a limited synthetic grid path for inbox and mutations. Cognito sub must map to a unique role. Access tokens require signature, issuer, client, expiry and token use. The server accepts no role from the browser. The local role selector is excluded from the hosted handler. Official preview, large Delhi data, private raster and public messaging callbacks are not deployed by this stack. No live AWS claim.
- Before apply, review account, region, inventory, image size, signing chain, certificate and pricing. Require explicit provisioning approval. Review a saved plan privately with short-lived credentials and no unrelated resources. Keep state and plans out of Git. Supply actual immutable ECR digest, region, optional GitHub provider and owner/repo. Bootstrap with empty subjects, then bind consenting test users by verified Cognito sub through a reviewed change. Validate a second plan for drift.
- Configure GitHub environment drill with required approval and only protected main. Set API_ORIGIN, CLIENT_ID and COGNITO_LOGIN from Terraform public_configuration, plus AWS_REGION, SITE_BUCKET and PUBLISH_ROLE. The manual workflow requires checks first. Its OIDC role may list this bucket and put objects only. No Lambda update or Terraform apply permission. Verify published hash, sign-in, rollback and denied access. Protect the callback origin. Retain prior immutable build hashes for rollback.
- Exercise actual source → state change → stream → Pipe → queue → idempotent worker and redacted logs. Inject invalid synthetic event only with approval, inspect DLQ after retries, verify duplicate handling and alarm. Compare billed duration and remaining credit. Before cleanup, obtain judging-window confirmation, stop producers, drain queues, preserve redacted evidence, review destruction plan, remove project-only objects and images, destroy approved stack, then verify logs, queues, buckets, images, IAM trust and residual billing. No automated destroy.
