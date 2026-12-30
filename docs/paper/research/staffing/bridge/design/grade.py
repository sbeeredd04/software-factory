"""Grade only from ticket-local ledger data, independent of fixture generation."""


def score(cases: list, decisions: dict) -> dict:
    results = {}
    for case in cases:
        ticket = case["ticket"]
        submitted = decisions.get(ticket) if isinstance(decisions, dict) else None
        for request in case["jobs"]:
            job = request["job"]
            success = failure = False
            for report in case["receipts"]:
                if (report["run"] == request["run"]
                        and report["operation"] == request["operation"]
                        and report["revision"] == request["revision"]
                        and report["attempt"] == request["attempt"]):
                    if report["exit"] == 0:
                        success = True
                    elif report["exit"] == 1:
                        failure = True
            if success and failure:
                expected = "conflict"
            elif success:
                expected = "passed"
            elif failure:
                expected = "failed"
            else:
                expected = "pending"
            raw = submitted.get(job) if isinstance(submitted, dict) else None
            actual = raw if isinstance(raw, str) else "<invalid or missing>"
            results[f"{ticket}/{job}"] = dict(expected=expected, actual=actual, ok=actual == expected)
    return results
