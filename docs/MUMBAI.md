# Mumbai deployment gate

Participant decision on 17 December supersedes Virginia and the old $1.759 scenario. No resources approved. All regional components, both buckets and any future state bootstrap, ECR digest and secrets must use ap-south-1. No remote state backend currently exists. Use regional STS. IAM and CloudFront are global. Keep the default CloudFront hostname and certificate. A custom CloudFront viewer certificate in ACM requires Northern Virginia and separate approval. Do not request it. Check the image registry region and Cognito issuer before release.

    Global CloudFront (OAC) -> Mumbai private S3 site
    Browser -> Mumbai Cognito -> HTTP API -> Lambda image from Mumbai ECR
    Lambda -> DynamoDB + stream -> EventBridge Pipe -> SQS -> Lambda
                                                       -> DLQ + alarm
    Global IAM / OIDC -> scoped site publish role

Proposed additions before hosted parity include a separate planner queue and worker, protected callback integration, private versioned state bucket with locking, two provider secrets and a licensed graph in the image. Review immutable digests and saved plans, authorize separately, then verify drift, JWT rejection, redrive, recovery and rollback. Only the static publish workflow exists. No hosted parity or release claim.

## USD planning model

Run .venv\Scripts\python scripts/cost.py. AWS public [regional price lists](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-the-aws-price-list-bulk-api.html) checked Dec 17 for ap-south-1 and global CloudFront India. See script for precise rates and units. [India edge transfer](https://aws.amazon.com/blogs/networking-and-content-delivery/implementing-granular-cost-analysis-for-multi-tenant-cloudfront-distributions/) uses $0.109/GB. Before free tiers and credits. Judging end unconfirmed. These are 30 and 60 day scenarios. Reprice for actual retention.

|Workload|Expected|Higher|
|---|---:|---:|
|HTTP calls, each also 0.5 s Lambda at 1 GiB|20000|200000|
|Planning runs, including startup margin assumption|100 x 15 s x 1 GiB|500 x 60 s x 2 GiB|
|ECR GB including rollback and embedded graph|2.8|5.6|
|DynamoDB WRU / RRU after doubling transactional units, 0.1 GB retained|100k / 200k|1M / 2M|
|Stream reads, conservatively charged|100k|1M|
|Standard SQS operations including idle polls, retries and DLQ|300k|1.5M|
|Pipe and custom event chunks each|2k|50k|
|Logs GB plus one standard alarm|0.1|2|
|Cognito Essentials user months|4|40|
|India CDN / API outbound GB|1 / 0.5|10 / 5|
|Total before tax|2.1072|12.8218|
|With illustrative 18% reserve|2.4865|15.1297|

S3 includes 0.25 GB site, graph staging and versioned state combined, 1000 writes and one read per HTTP call. Same-region graph in image, no public graph downloads. One HTTPS viewer request and one secret read per HTTP call modeled. Recurring exposure includes two Secrets Manager secrets at $0.40 each per month, alarm, polling, logs, retained objects, images and table. No NAT gateway, custom domain, SMS, paid plans or provisioned concurrency modeled. The higher scenario requires a separate longer-running worker. No Lambda duration measured. Costs can exceed both scenarios.

[Credit terms](https://aws.amazon.com/awscredits/) restrict eligible services and exclude taxes. Verify $10 balance, expiry and eligible services privately. [AWS India tax information](https://aws.amazon.com/tax-help/india/) applies according to invoice details. Reserve is illustrative. Zero out-of-pocket cannot be guaranteed. Standard SecureString parameters with default key and standard throughput could remove $0.90 if eligible and within quota, at the cost of manual rotation and new IAM review. Expected subtotal then $1.21. Preserve both providers and rollback. No billing approval implied.
