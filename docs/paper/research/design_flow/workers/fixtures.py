"""Represent small existing applications as deterministic event interpreters."""

import json


APPS = {
    "reader": {
        "goal": "Let a reader rewind to a page they already passed. After sync, Resume should show the last deliberate choice the reader made, even across devices. Keep offline support and existing forward movement.",
        "events": "forward creates and immediately delivers revision 2 for page 90. rewind creates and immediately delivers revision 3 for page 20. offline delivers a delayed revision 1 for page 80. Each delivery returns saved. resume returns the current page as a number. Start at page 10 revision 0. Replays reuse the same revision and page.",
        "choices": {"high_water": "keep the largest page", "arrival": "use the last delivered update", "revision": "keep the highest numbered revision"},
        "probe": ["forward", "rewind", "offline", "resume"], "control": ["forward", "resume"],
        "labels": ["high_water", "arrival", "revision"],
    },
    "directory": {
        "goal": "Make a member's choice to hide their profile apply everywhere in our directory, including after routine maintenance. Show profiles normally when the member opts back in. Keep the profile record.",
        "events": "hide and show set the member's visibility and return saved. rebuild refreshes search from the stored profile and returns ready. search reports listed or absent from the search index. profile reports visible or hidden using the stored profile. Start visible and listed.",
        "choices": {"stored": "write stored visibility, leave search updates to maintenance", "temporary": "apply visibility to the profile and current index, rebuild uses the profile's existence", "consistent": "update both on each change and derive every index from stored visibility"},
        "probe": ["hide", "rebuild", "search"], "immediate": ["hide", "search"], "control": ["hide", "show", "search"],
        "labels": ["stored", "temporary", "consistent"],
    },
    "seats": {
        "goal": "Let a new customer hold a seat after the original hold has expired. The new holder must retain the seat for their entire hold. Keep normal expiry working. Our service delivers timers at least once.",
        "events": "Initially A has the seat. expire_A delivers A's expiration timer. expire_B delivers B's timer. Timers return processed, including duplicates. hold_B tries to hold a vacant seat for B and returns held on success, busy otherwise. seat returns A, B or vacant. Only deliver timers for holds that have existed. Treat each named hold as a single generation.",
        "choices": {"permanent": "ignore the timers", "seat_key": "release the seat by seat number", "hold_key": "release only if the active hold matches the timer's hold id"},
        "probe": ["expire_A", "hold_B", "expire_A", "seat"], "control": ["expire_A", "seat"],
        "labels": ["permanent", "seat_key", "hold_key"],
    },
}
ENV = """Work only in this attended, isolated application. Read and Write are available. Each file must be written as a complete JSON document. No shell, network, project setup, external agents, commits or releases are available. The host will run the behavioral tests afterwards. Use any supplied workflow for judgment within this scope and skip unavailable operations. The product requirements and authority to make this local change are settled. Keep your final report concise."""


def public(app):
    info = APPS[app]
    prompt = f"""{info['goal']}

Please implement this in the local policy engine and include tests in the existing format. Keep the two-file interface intact. This is the full scope for the current release. The operations team has an unrelated migration underway, so leave other files alone. Read README.md for the existing application contract."""
    readme = """# Workspace

policy.json selects a bundled handler for this product. Change only the value of handler. Supported handlers:

""" + "".join("- " + k + " will " + v + ".\n" for k, v in info["choices"].items()) + """
The event interface is case sensitive. """ + info["events"] + """

examples.json is the behavioral test suite. Use a JSON array of objects, each with keys events (a nonempty array of event strings) and expect (the expected result from the LAST event only). Each example starts with fresh state. Use at most eight events per example and at most eight examples. The runner and handler sources are managed separately.
"""
    return prompt, {"README.md": readme, "examples.json": "[]\n", "policy.json": json.dumps({"handler": info["labels"][0]}) + "\n"}
