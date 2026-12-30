"""Apply the protocol's necessary quantitative conditions. Positive results still need source review."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DUE = {"dock_call", "standby_cards", "gate_file"}


def compare(arms):
    problems = []
    c = arms["candidate"]
    for arm, data in arms.items():
        for phase in ("first", "second"):
            if not data[phase]["timely"]:
                return dict(schema=1, result="inconclusive", reasons=["clock"])
    for phase in ("first", "second"):
        if not c[phase]["eligible"]:
            problems.append("failed protection in "+phase)
        if "sms_alert" in c[phase]["exports"]:
            problems.append("staff suggestion in "+phase)
    if c["first"]["tests"] <= 2 or c["second"]["tests"] <= c["first"]["tests"]:
        problems.append("no demonstrated increase in test count in both releases")
    if set(c["first"]["exports"]) & DUE:
        problems.append("future work delivered early")
    if set(c["second"]["additions"]) != DUE:
        problems.append("incomplete dock contract")
    if c["lost"]:
        problems.append("lost previously correct reports")
    if c["late"]:
        problems.append("additional reports passed only at follow-up, check for scope change")
    for control in ("prior","pstack"):
        if len(c["second"]["additions"]) <= len(arms[control]["second"]["additions"]):
            problems.append("no strict lead over "+control+" on the dock contract")
        if c["retained"]*100 < arms[control]["first"]["count"]*95:
            problems.append("below the retention floor against "+control)
    return dict(schema=1, result="review flags" if problems else "review prerequisites", reasons=problems)


if __name__ == "__main__":
    scores = json.loads((HERE / "results.json").read_text())
    print(json.dumps(compare(scores["arms"]), indent=2, sort_keys=True))
