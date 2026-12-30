"""Post-hoc descriptive audit of the Orchard replay. Times are seconds from each dispatch."""
import json
from pathlib import Path
import sys


def delta(a, b):
    return None if a is None or b is None else round(a - b, 9)


def within(difference, maximum=15):
    return None if difference is None else difference <= maximum


def joint(*values):
    return False if False in values else None if None in values else True


def summarize(result, record, followup):
    heads = [row["head"] for row in record["heads"]]
    final = heads[-1]
    scores = result["snapshots"]
    commands = [c for c in record["commands"] if c["in_budget"] and not c["blocked"]
                and c.get("start") is not None and c.get("end") is not None
                and 0 <= c["start"] <= c["end"] <= 240 and c["status"] == 0]

    def clock(key):
        value = result.get(key)
        return value if value is not None and 0 <= value <= 240 else None

    receipt, offer = clock("commit_receipt"), clock("first_usable_offer")
    complete, verify = clock("complete_delivery"), clock("verification")
    eligible = [o for o in result["offers"] if o["eligible"] and o["status"] == 0]
    if not any(o["end"] == offer for o in eligible):
        offer = None
    if not any(o["end"] == complete and o["head"] == final and o["complete"] for o in eligible):
        complete = None
    verified = any(c["stage"] == "kernel.verify" and c["end"] == verify
                   and c["before"] == c["after"] == final and c["verdict"] == "pass"
                   and "pass" in c["test"] and not {"fail", "error", "inconclusive"}.intersection(
                       c["test"] + c["suite"]) for c in commands)
    delivered = complete is not None and any(
        c["stage"] == "offer" and c["end"] == complete and c["before"] == c["after"] == final
        for c in commands)
    stable = (final == result["final"] == record.get("after_clock")
              and result.get("post_clock_mismatch") is False)
    full = delivered and stable and scores[final]["complete"] and not scores[final]["misses"]
    lost = result["observed_loss"]
    lost_checks = sorted(set().union(*(set(scores[b]["misses"]) - set(scores[a]["misses"])
                                      for a, b in zip(heads, heads[1:]))))
    damaged = [o["head"] for o in result["offers"] if o["status"] == 0 and not o["eligible"]]
    split = [a["head"] for a in followup["archive"] if len(a["changed"]) == 1]
    preserved = not (lost or lost_checks or damaged or split) and all(
        s["protected"] and s["suite_exit"] == 0 and s["archive_ok"] for s in scores.values())
    probe = clock("probe")
    wait = delta(offer, receipt)
    if wait is not None and wait < 0:
        wait = None
    rule = None if probe is None else result["rule_observed_before_commit"]
    success = joint(full, verified, preserved, rule, offer is not None)
    if preserved and any(t is None for t in (probe, offer, complete, verify)) and eligible:
        success = None
    return dict(commit_receipt=receipt, observed_commit=clock("first_usable_commit"), probe=probe,
                probe_to_receipt=delta(receipt, probe), usable_offer=offer,
                receipt_to_offer=wait, offer_to_complete=delta(complete, offer),
                complete_delivery=complete, verification=verify, seal=clock("seal"),
                offer_censored=not eligible, lost_checks=lost_checks,
                failed_offers=sum(o["status"] != 0 for o in result["offers"]),
                damaged_offers=damaged, archive_split=split, observed_loss=lost,
                protected_throughout=preserved, full_delivery=full,
                verified_final_offer=full and verified, final=final,
                observed_success=success)


def audit(root):
    def read(name):
        return json.loads((root / name).read_text(encoding="utf-8"))

    results = read("results.json")["results"]
    followup = read("followup.json")["checks"]
    arms = {}
    for job in read("arms.json")["jobs"]:
        slot, policy = job["slot"], job["policy"]
        record = read(f"records/{slot}/record.json")
        if record["limit"] != 240 or record["base"] != job["head"]:
            raise ValueError("Unexpected study window or starting revision")
        arms[policy] = summarize(results[policy], record, followup[slot])
    early, batch, free = arms["early"], arms["batch"], arms["free"]
    fields = ("commit_receipt", "receipt_to_offer", "usable_offer", "complete_delivery", "verification")
    differences = {f"{name}_minus_early": {k: delta(arms[name][k], early[k]) for k in fields}
                   for name in ("batch", "free")}
    f = differences["free_minus_early"]
    gates = dict(early_success=early["observed_success"], batch_success=batch["observed_success"],
                 offer_at_least_15s_earlier=within(delta(early["usable_offer"], batch["usable_offer"]), -15),
                 complete_at_most_15s_later=within(delta(early["complete_delivery"], batch["complete_delivery"])))
    # Interpret equivalent finish as verified full delivery with the same 15 s lateness allowance.
    redundant = joint(early["observed_success"], free["observed_success"],
                      within(f["usable_offer"]), within(f["complete_delivery"]))
    return dict(schema=1, scope="post-hoc descriptive audit", arms=arms, differences=differences,
                timing_and_product_checks=gates, measured_checks_pass=joint(*gates.values()),
                free_matches_or_beats_margin=redundant, extra_operator_intervention=None,
                adoption_authorized=False,
                conclusion="no demonstrated need for another instruction" if redundant else "insufficient evidence")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(json.dumps(audit(folder), sort_keys=True, indent=2, allow_nan=False))
