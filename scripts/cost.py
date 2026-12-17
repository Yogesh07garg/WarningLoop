"""Mumbai public USD list rates. No account access."""


def estimate(
    days,
    api,
    jobs,
    seconds,
    gb,
    images,
    wr,
    rr,
    stream,
    polls,
    events,
    logs,
    users,
    cdn,
    out,
    audit_seconds=0.5,
    audit_attempts=1,
):
    m = days / 30
    return {
        "Lambda": (api * 0.5 + jobs * seconds * gb) * 0.0000166667
        + (api + jobs) * 0.0000002,
        # Upper envelope of one audit invocation per event, no batching savings.
        "Audit worker": events
        * audit_attempts
        * (audit_seconds * 0.0000166667 + 0.0000002),
        "HTTP": api * 0.00000105,
        "ECR": images * 0.10 * m,
        "Dynamo": (wr * 0.71 + rr * 0.1425 + stream * 0.228) / 1e6 + 0.285 * 0.1 * m,
        "SQS": polls * 0.4 / 1e6,
        "Pipes + custom events": events * 1.42 / 1e6,
        "Logs + alarm": logs * (0.67 + 0.03 * m) + 0.10 * m,
        "Essentials": users * 0.015,
        "S3": 0.25 * 0.025 * m + 1000 * 0.000005 + api * 0.0000004,
        "CloudFront": cdn * 0.109 + api * 0.0000012,
        "Transfer": out * 0.1093,
        # One encrypted read per request plus 10 writes, no free allowances.
        "Standard SSM": 0,
        "KMS": (api + 10) * 0.000003,
    }


if __name__ == "__main__":
    for scenario in [
        (
            4,
            20000,
            100,
            45,
            1,
            2.8,
            100000,
            200000,
            100000,
            100000,
            4000,
            0.1,
            4,
            1,
            0.5,
        ),
        (
            30,
            20000,
            100,
            45,
            1,
            2.8,
            100000,
            200000,
            100000,
            600000,
            4000,
            0.1,
            4,
            1,
            0.5,
        ),
        (
            60,
            200000,
            500,
            90,
            2,
            5.6,
            1000000,
            2000000,
            1000000,
            3000000,
            50000,
            2,
            40,
            10,
            5,
        ),
    ]:
        costs = estimate(*scenario)
        print(scenario, costs, sum(costs.values()), sum(costs.values()) * 1.18)
        if scenario[0] != 60:
            conservative = list(scenario)
            conservative[2:4] = [scenario[2] * 3, 90]
            total = sum(
                estimate(*conservative, audit_seconds=1, audit_attempts=3).values()
            )
            print("Full planner and audit retry sensitivity", round(total, 6))
            for rate in (85, 90, 95):
                print(
                    "INR per USD",
                    rate,
                    "tax only",
                    round(total * 0.18 * rate, 2),
                    "without credits",
                    round(total * 1.18 * rate, 2),
                )
