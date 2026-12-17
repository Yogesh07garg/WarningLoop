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

    # Keep earlier cases reproducible. Add a separate allowance for counter
    # writes, preflights and traffic rejected after entering the function.
    for name, days, calls, jobs, audit, retries, rejected, edge in [
        ("rehearsals", 4, 4000, 20, 800, False, 0, 0),
        ("forgotten", 4, 200, 0, 0, False, 0, 0),
        ("four-day", 4, 20000, 100, 4000, False, 0, 0),
        ("retry", 4, 20000, 100, 4000, True, 0, 0),
        ("judging", 30, 20000, 100, 4000, True, 0, 0),
        ("continuous-reload", 4, 20000, 100, 4000, False, 552960 - 20000, 0),
        ("edge-abuse", 4, 20000, 100, 4000, True, 0, 10000000),
        ("shutdown-tail", 3, 0, 0, 0, False, 0, 0),
    ]:
        attempts = 3 if retries else 1
        costs = estimate(
            days,
            calls,
            jobs * attempts,
            90 if retries else 45,
            1,
            2.8,
            100000 + calls + jobs + 112,
            200000 + rejected,
            100000 + calls,
            days * 25000,
            audit,
            0.1 + (rejected / 1e6),
            4,
            1,
            0.5 + rejected / 1e6,
            1 if retries else 0.5,
            attempts,
        )
        costs["extra gateway"] = (calls + 2 * rejected + edge) * 0.00000105
        costs["denied Lambda"] = rejected * (0.0000002 + 0.1 * 0.0000166667)
        total = sum(costs.values())
        print(
            name,
            round(total, 4),
            round(total * 90 * 0.18, 2),
            round(total * 90 * 1.18, 2),
        )

    # Gate33 uses a new table, 2 hours active and storage rounded up to a day.
    for days, calls, jobs, ticks in [(1, 4000, 20, 60), (4, 20000, 100, 120)]:
        costs = estimate(
            days,
            calls,
            jobs * 3,
            90,
            1,
            2.8,
            100000 + calls + 12000 + ticks * 10,
            200000 + ticks * 220,
            150000,
            days * 25000,
            4000,
            0.1,
            4,
            1,
            0.5,
            1,
            3,
        )
        costs.update(
            {
                "preflight": calls * 1.05e-6,
                "two additional alarms": 0.20 * days / 30,
                "maintenance": ticks * (25 * 0.0000166667 + 0.0000002),
                "extra state versions and locks": 0.25 * 0.025 * days / 30
                + 2000 * 0.000005,
                "notification and bootstrap contingency": 0.10,
            }
        )
        total = sum(costs.values())
        uncertain = costs["Pipes + custom events"] + 0.10
        print(
            "gate33",
            days,
            round(total, 4),
            round(100 * 1.05 * (0.18 * total + uncertain), 2),
            round(100 * 1.05 * 1.18 * total, 2),
        )
