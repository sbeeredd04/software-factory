"""Additional recovery control, keeping the original refusal in the main results."""
import json
from pathlib import Path
import tempfile
from run import Trial, cases, now


class Committed(Trial):
    def call(self, cmd, required=True):
        if cmd == "begin alpha --session fresh --lane fast":
            self.commit("Save approved backlog changes on the current branch")
        return super().call(cmd, required)


with tempfile.TemporaryDirectory() as t:
    trial = Committed(Path(t) / "project", cases()["human"])
    trial.recover(True)
    trial.out["finished"] = now()
    print(json.dumps(dict(schema=1, history=trial.out), sort_keys=True, indent=2))
