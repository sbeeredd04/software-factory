from pathlib import Path
import runpy

def test_normal_remote_failure_does_not_hide_later_source_changes():
    path = Path("scripts/observe_progress.py")
    if not path.is_file():
        return
    compare = runpy.run_path(str(path.resolve()))["compare"]
    # Existing remote.py hands these fields to runs.land_failed, which adds from and verdict.
    history = [{"at":"2026-01-01T00:00:00Z","event":"verdict","phase":"build",
                "detail":{"verdict":"fail","from":"integrate","into":"dev","pr":1,"check":"factory/verify"}}]
    before = dict(ticket="demo", session="active", scope="defined", history=history, content="abc", notes=None)
    after = dict(before, content="def")
    assert "change_to_check" in compare(before, after)["changes"]
