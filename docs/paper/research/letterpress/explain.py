"""Capture the transition around the committed recovery probe."""
import json
import tempfile
from pathlib import Path
from run import Trial, cases


class Diagnostic(Trial):
    def call(self, cmd, required=True):
        if cmd == "begin alpha --session fresh --lane fast":
            self.commit("Save approved backlog changes on the current branch")
            head = self.git("rev-parse", "HEAD")
            parent = self.git("rev-parse", "HEAD^")
            self.out["before"] = dict(
                files=self.git("diff", "--name-only", "HEAD^", "HEAD").splitlines(),
                title=self.ticket.read_text().splitlines()[-1],
                branch=self.git("branch", "--show-current"),
            )
            result = super().call(cmd, required)
            checkout = self.git("rev-parse", "HEAD")
            self.out["after"] = dict(current=checkout==head, previous=checkout==parent,
                                     title=self.ticket.read_text().splitlines()[-1],
                                     branch=self.git("branch", "--show-current"),
                                     error=result[1].get('error',{}).get('code'))
            return result
        return super().call(cmd, required)


with tempfile.TemporaryDirectory() as t:
    trial = Diagnostic(Path(t) / "project", cases()["human"])
    trial.recover(True)
    print(json.dumps(dict(schema=1,before=trial.out["before"],after=trial.out["after"]), sort_keys=True, indent=2))
