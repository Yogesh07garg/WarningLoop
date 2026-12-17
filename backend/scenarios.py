"""Clock-driven synthetic workloads. No provider or wall-clock calls."""

import random

from .drill import seed

SCENARIOS = ("Cold wave", "Flood", "Heatwave")


def scenario(number, hazard):
    if hazard not in SCENARIOS:
        raise ValueError("Unknown scenario")
    drill = seed(number, 500)
    rng = random.Random(number)
    for row in drill["rows"]:
        row["node"] = rng.choice([11, 16, 61, 66]) + rng.choice(
            [0, 1, 2, 10, 11, 12, 20, 21, 22]
        )
        row["ack"] = False
        if hazard != "Cold wave":
            row["factors"]["Limited heating"] = None
    drill.update(
        scenario=hazard,
        timeline=[],
        backup={"position": 0, "available": True, "elapsed": 0},
    )
    return drill


def step(drill):
    minute = drill["clock"] // 60
    if minute > 30:
        return
    # H-001 belongs to the interactive household. Never simulate its consent,
    # acknowledgement, contact or request. Leave accepted claims for review.
    started = {drill.get("started"), drill["backup"].get("started")}
    count = 0
    for row in drill["rows"][1:]:
        if row["id"] in started or row["ack"] or row["contact"] != "Pending":
            continue
        delay = 5 * (1 + (row["id"] * 17 + drill["seed"]) % 6)
        if row["id"] % 5 and delay <= minute and minute not in (10, 15):
            row["ack"] = True
            count += 1
    events = [f"{count} simulated receipts"]
    if minute == 10:
        drill["closed"] = True
        events.append("link 0 to 1 closed")
    if minute in (10, 15):
        events.append("simulated communication outage")
    if minute == 15:
        drill["backup"]["available"] = False
        events.append("volunteer 02 unavailable")
    if minute == 20:
        events.append("communication restored")
    if minute == 25:
        drill["closed"] = False
        events.append("link reopened")
    if minute == 30:
        drill["backup"]["available"] = True
        events.append("volunteer 02 available")
    drill["timeline"].append({"minute": minute, "events": events})
