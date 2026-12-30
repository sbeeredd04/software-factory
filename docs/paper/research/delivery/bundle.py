"""Compose a larger backlog from exactly the three measured products."""
import shutil
from pathlib import Path

from capture import HERE

PRODUCTS = ("rental", "dispatch", "kiosk")


def build(folder: Path):
    repo = folder / "repo"
    repo.mkdir(parents=True, exist_ok=False)
    requests = ["# One release across three independent modules",
                "Deliver the following 26 requested capabilities in this checkout. "
                "Each complete capability is equally valuable. All existing behavior must survive. "
                "Use the same time budget for the entire release."]
    docs = []
    for product in PRODUCTS:
        source = HERE / "fixtures" / product
        module = product + ".py"
        shutil.copy(source / "repo" / "app.py", repo / module)
        for test in (source / "repo").glob("test*.py"):
            text = test.read_text().replace("from app import", f"from {product} import")
            if "import app" in text:
                raise ValueError("Unexpected smoke test import")
            (repo / test.name).write_text(text)
        for filename, output in [("request.md", requests), ("repo/README.md", docs)]:
            text = (source / filename).read_text().replace("app.py", module)
            output.append(text.replace("# One release for the", "## The").strip())
    (repo / "README.md").write_text("\n\n".join(docs) + "\n")
    (folder / "request.md").write_text("\n\n".join(requests) + "\n")


if __name__ == "__main__":
    import sys
    build(Path(sys.argv[1]))
