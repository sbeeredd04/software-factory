"""Harbor agents for the SWE-bench Pro comparison: baseline Claude Code, Claude Code + factory,
and Claude Code + pstack.

The arms are one class with two switches, `FACTORY` and `PSTACK`. They share the Claude Code
version, model, permission mode, disabled web tools, Stop hook and environment preparation, so
the plugins and the entry command (`/factory:start` or `/pstack:poteto-mode`) are the only
differences. Use with `PYTHONPATH=bench/swe-pro harbor run -a arms:BaselineClaude` (or
`arms:FactoryClaude`, `arms:PstackClaude`).

Patch capture follows Scale's `locked_claude_code.py` but diffs against the commit recorded
after setup, so the factory's own setup commit and its `.factory/` and `.claude/` state never
reach the graded patch, and commits the agent made itself are still included.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path

from harbor.agents.installed.claude_code import ClaudeCode
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from capture import CAPTURE, REPO, STATE
from harness import (
    API_HOST, BASH_DEFAULT_TIMEOUT_MS, STOP_HOOK_COMMAND, STOP_HOOK_PATH, STOP_LOG,
    claude_env, hosts_entries, pin_hosts_command,
)

ROOT = Path(__file__).resolve().parents[2]
SRC = "/opt/factory-src"
MARKETPLACE = "software-factory"
MODULES = ("factory", "factory-design")
# pstack is installed from a local clone of cursor/plugins pinned to this commit (pstack 0.15.51,
# the generated Claude Code tree under harness/pstack/claude-code). Clone it into vendor/ first.
PSTACK_REPO = Path(__file__).resolve().parent / "vendor" / "cursor-plugins"
PSTACK_COMMIT = "eae858f3b0c8f6feb1cc2b37095d13133261fc58"
PSTACK_TREE = "harness/pstack/claude-code"
PSTACK_SRC = "/opt/pstack-src"
PSTACK_MARKETPLACE = "cursor-plugins"
PSTACK_ENTRY = "/pstack:poteto-mode"
# Every pstack role names the session model family at pstack's default effort, replacing the
# Opus, Fable and Gemini defaults. A model value (not inherit-parent) keeps pstack's own
# poteto-agent worker. harness.claude_env also forces every subagent onto the session model.
PSTACK_ROLES = (
    "feature, refactoring", "bug-fix", "perf-issue", "hillclimb", "judgment and prose",
    "arena runners", "arena cross-judge pool", "swarm workers", "interrogate reviewers",
)
PSTACK_EFFORT = {
    "arena runners": "sonnet high", "arena cross-judge pool": "sonnet high",
    "swarm workers": "sonnet high", "interrogate reviewers": "sonnet high",
}
PSTACK_RULE = (
    "# pstack model configuration, written by the benchmark harness: every role runs the\n"
    "# session model family so all arms run the same model.\n# defaults: 3\n# budget: large (xhigh)\n"
    + "".join(f"{role}: {PSTACK_EFFORT.get(role, 'sonnet xhigh')}\n" for role in PSTACK_ROLES)
)
# Generic per-language test command, as a developer would configure it. Never derived from
# the task's hidden tests.
CHECKS = (
    f"{REPO}; if [ -f go.mod ]; then echo 'go test ./...'; "
    "elif [ -f package.json ]; then echo 'npm test'; else echo 'python3 -m pytest -q'; fi"
)
# The factory CLI needs Python >= 3.11 on PATH as python3.N. Installed in both arms, so the
# environments stay identical; the project's own python3 is untouched.
NEWER_PYTHON = (
    "for v in 3.13 3.12 3.11; do command -v python$v >/dev/null && exit 0; done; "
    "python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && exit 0; "
    "curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/opt/uv UV_NO_MODIFY_PATH=1 sh >/dev/null; "
    "UV_PYTHON_INSTALL_DIR=/opt/py /opt/uv/uv python install 3.12 >/dev/null; "
    'ln -sf "$(UV_PYTHON_INSTALL_DIR=/opt/py /opt/uv/uv python find 3.12)" /usr/local/bin/python3.12; '
    "python3.12 --version"
)
ARCHIVE_APT = (
    "sed -i -e 's|deb.debian.org/debian-security|archive.debian.org/debian-security|g' "
    "-e 's|security.debian.org|archive.debian.org|g' -e 's|deb.debian.org|archive.debian.org|g' "
    "-e '/buster-updates/d' -e '/bullseye-updates/d' /etc/apt/sources.list 2>/dev/null; "
    "apt-get -o Acquire::Check-Valid-Until=false update >/dev/null 2>&1; "
    "apt-get install -y --no-install-recommends curl bash procps ca-certificates >/dev/null 2>&1 || true"
)


def stage_plugins() -> Path:
    """Export the committed plugins (not the working tree) so every trial runs the same code."""
    out = Path(tempfile.mkdtemp(prefix="factory-src-"))
    archive = subprocess.run(
        ["git", "-C", str(ROOT), "archive", "HEAD", ".claude-plugin", "plugins"],
        check=True, capture_output=True,
    ).stdout
    subprocess.run(["tar", "-x", "-C", str(out)], input=archive, check=True)
    return out


def stage_pstack() -> Path:
    """Export pstack's Claude Code tree at PSTACK_COMMIT under a one-plugin marketplace."""
    if not (PSTACK_REPO / ".git").exists():
        raise RuntimeError(f"clone cursor/plugins into {PSTACK_REPO} and fetch {PSTACK_COMMIT}")
    out = Path(tempfile.mkdtemp(prefix="pstack-src-"))
    archive = subprocess.run(
        ["git", "-C", str(PSTACK_REPO), "archive", "--prefix=pstack/", PSTACK_COMMIT + ":" + PSTACK_TREE],
        check=True, capture_output=True,
    ).stdout
    subprocess.run(["tar", "-x", "-C", str(out)], input=archive, check=True)
    (out / ".claude-plugin").mkdir()
    (out / ".claude-plugin" / "marketplace.json").write_text(json.dumps({
        "name": PSTACK_MARKETPLACE, "owner": {"name": "Cursor"},
        "plugins": [{"name": "pstack", "source": "./pstack"}],
    }, indent=2) + "\n")
    return out


def harness_commit() -> str:
    """The commit the plugins were staged from, with `+dirty` when tracked files differ."""
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True).stdout.strip()
    return sha + ("+dirty" if dirty else "")


def trust_script(config_dir: str) -> str:
    return (
        f"{REPO}; python3 - \"$repo\" <<'PY'\n"
        "import json, pathlib, sys\n"
        f"p = pathlib.Path({config_dir!r}) / '.claude.json'\n"
        "d = json.loads(p.read_text()) if p.exists() else {}\n"
        "d.setdefault('projects', {}).setdefault(sys.argv[1], {})['hasTrustDialogAccepted'] = True\n"
        "p.write_text(json.dumps(d))\n"
        "PY"
    )


def local_marketplace_script() -> str:
    return (
        f"{REPO}; python3 - <<'PY'\n"
        "import json, pathlib\n"
        "p = pathlib.Path('.claude/settings.json')\n"
        "d = json.loads(p.read_text())\n"
        f"d.setdefault('extraKnownMarketplaces', {{}})[{MARKETPLACE!r}] = "
        f"{{'source': {{'source': 'directory', 'path': {SRC!r}}}}}\n"
        "p.write_text(json.dumps(d, indent=2) + '\\n')\n"
        "PY"
    )


class BaselineClaude(ClaudeCode):
    FACTORY = False
    PSTACK = False

    @classmethod
    def arm(cls) -> str:
        return "factory" if cls.FACTORY else "pstack" if cls.PSTACK else "baseline"

    @staticmethod
    def name() -> str:
        return "claude-code-bench"

    def _meta(self, **fields) -> None:
        path = self.logs_dir / "bench-meta.json"
        data = json.loads(path.read_text()) if path.exists() else {}
        data.update(fields)
        path.write_text(json.dumps(data, indent=1))

    def _claude_env(self) -> dict[str, str]:
        # Same settings on both arms. The factory is the only intended difference.
        return claude_env(
            self._resolve_auth_env(),
            (self.environment_logs_dir / "sessions").as_posix(),
        )

    async def install(self, environment: BaseEnvironment) -> None:
        """The native installer needs no Node; upstream's apt nodejs step fails on bullseye."""
        if await self.is_requested_version_installed(environment):
            return
        try:
            await self.ensure_system_dependencies(environment, ("curl", "bash", "procps"))
        except Exception as exc:  # noqa: BLE001 - EOL Debian mirrors 404; retry via the archive
            self.logger.warning(f"apt failed ({str(exc)[:100]}); retrying via archive.debian.org")
            await self.exec_as_root(environment, ARCHIVE_APT, timeout_sec=900)
        target = self._version or "latest"
        await self.exec_as_agent(
            environment,
            command=(
                # The download fails transiently (HTTP/2 stream resets); retry before giving up.
                "set -uo pipefail; for i in 1 2 3 4; do "
                "curl -fsSL --retry 3 https://downloads.claude.ai/claude-code-releases/bootstrap.sh"
                f" | bash -s -- {shlex.quote(target)} && break; [ $i = 4 ] && exit 1; sleep $((i * 10)); done && "
                "echo 'export PATH=\"$HOME/.local/bin:$PATH\"' >> ~/.bashrc && "
                'export PATH="$HOME/.local/bin:$PATH" && claude --version'
            ),
            timeout_sec=900,
        )

    async def _pin_api_hosts(self, environment: BaseEnvironment) -> None:
        """Pin api.anthropic.com from FACTORY_API_HOSTS so the locked container skips DNS.

        The addresses are resolved on the host at run start. An empty variable does nothing.
        """
        raw = os.environ.get("FACTORY_API_HOSTS", "")
        ips = [part.strip() for part in raw.split(",") if part.strip()]
        if not ips:
            return
        entries = hosts_entries(ips, API_HOST)
        await self.exec_as_root(environment, pin_hosts_command(entries, API_HOST))
        self._meta(api_host=API_HOST, api_host_count=len(entries))

    async def configure(self, environment: BaseEnvironment) -> None:
        await super().configure(environment)
        await self._pin_api_hosts(environment)
        await self.exec_as_root(environment, f"mkdir -p {STATE} && chmod 777 {STATE}")
        start = await self.exec_as_agent(
            environment,
            f"{REPO}; git rev-parse HEAD > {STATE}/base_sha; "
            f"git ls-files --others --exclude-standard > {STATE}/untracked_at_start; cat {STATE}/base_sha; "
            "git status --porcelain | wc -l; pwd",
        )
        base, dirty, repo = (start.stdout or "").split()[-3:]
        await self.exec_as_agent(
            environment,
            "git config --global user.name bench && git config --global user.email bench@localhost",
        )
        py = await self.exec_as_root(environment, NEWER_PYTHON, timeout_sec=900)
        remotes = await self.exec_as_agent(environment, f"{REPO}; git remote -v")
        self._meta(arm=self.arm(), base_sha=base,
                   harness_commit=harness_commit(),
                   dirty_files_at_start=int(dirty), repo=repo,
                   newer_python=(py.stdout or "").strip()[-80:],
                   git_remotes=(remotes.stdout or "").strip()[:1000],
                   bash_default_timeout_ms=int(BASH_DEFAULT_TIMEOUT_MS),
                   disable_background_tasks=True,
                   docker_platform=os.environ.get("DOCKER_DEFAULT_PLATFORM", ""),
                   native_amd64=os.environ.get("FACTORY_NATIVE_AMD64") == "1")
        if self.FACTORY:
            await self._factory_setup(environment)
        else:
            # The factory arm gets this hook from the plugin. The other arms need the same one.
            await self._install_stop_hook(environment)
        if self.PSTACK:
            await self._pstack_setup(environment)
        await self.exec_as_agent(environment, f"{REPO}; git rev-parse HEAD > {STATE}/setup_sha")

    async def _install_stop_hook(self, environment: BaseEnvironment) -> None:
        """Baseline only: one Stop hook, the same decision the factory plugin runs."""
        script = (ROOT / "plugins" / "factory" / "factory_cli" / "stop_hook.py").read_text(encoding="utf-8")
        remote = str(Path(STOP_HOOK_PATH).parent)
        await self.exec_as_root(environment, f"mkdir -p {remote} && chmod 755 {remote}")
        await self.exec_as_root(
            environment,
            f"cat > {STOP_HOOK_PATH} <<'PY'\n{script}\nPY\nchmod 755 {STOP_HOOK_PATH}",
        )
        merge = (
            "import json, pathlib\n"
            "p = pathlib.Path('.claude/settings.json')\n"
            "p.parent.mkdir(parents=True, exist_ok=True)\n"
            "doc = json.loads(p.read_text()) if p.exists() else {}\n"
            "hooks = doc.setdefault('hooks', {})\n"
            "stop = hooks.setdefault('Stop', [])\n"
            f"entry = {{'hooks': [{{'type': 'command', 'command': {STOP_HOOK_COMMAND!r}}}]}}\n"
            "if entry not in stop:\n"
            "    stop.append(entry)\n"
            "p.write_text(json.dumps(doc, indent=2) + '\\n')\n"
        )
        await self.exec_as_agent(environment, f"{REPO}; python3 - <<'PY'\n{merge}PY")

    async def _factory_setup(self, environment: BaseEnvironment) -> None:
        """Install the plugins from this checkout and run the kernel's setup. Not measured."""
        staged = stage_plugins()
        try:
            await self.exec_as_root(environment, f"mkdir -p {SRC}")
            for part in (".claude-plugin", "plugins"):
                await environment.upload_dir(staged / part, f"{SRC}/{part}")
        finally:
            subprocess.run(["rm", "-rf", str(staged)], check=False)
        await self.exec_as_root(environment, f"chmod -R a+rX {SRC}")
        env = self._claude_env()
        kernel = f'python3 {SRC}/plugins/factory/bin/factory --project "$repo"'
        checks = (await self.exec_as_agent(environment, CHECKS)).stdout.strip()
        for step in ("setup", f"config set-checks --test {shlex.quote(checks)}", "setup"):
            await self.exec_as_agent(environment, f"{REPO}; {kernel} {step}", env=env)
        await self.exec_as_agent(environment, local_marketplace_script())
        doctor = await environment.exec(command=f"{REPO}; {kernel} doctor", env=env)
        claude = 'export PATH="$HOME/.local/bin:$PATH"; ' + REPO + "; claude "
        await self.exec_as_agent(environment, claude + f"plugin marketplace add {SRC}", env=env)
        for module in MODULES:
            await self.exec_as_agent(
                environment, claude + f"plugin install {module}@{MARKETPLACE} --scope project", env=env,
            )
        listed = await environment.exec(command=claude + "plugin list --json", env=env)
        await self.exec_as_agent(environment, trust_script(env["CLAUDE_CONFIG_DIR"]))
        await self.exec_as_agent(
            environment, f"{REPO}; git add -A && git commit -qm 'factory setup'",
        )
        self._meta(
            checks_test=checks,
            doctor=_json_or_text(doctor.stdout),
            plugins_ok=all(f"{m}@{MARKETPLACE}" in (listed.stdout or "") for m in MODULES),
        )

    async def _pstack_setup(self, environment: BaseEnvironment) -> None:
        """Install pstack from the pinned clone at project scope and pin its roles to the
        session model. Not measured."""
        staged = stage_pstack()
        try:
            await self.exec_as_root(environment, f"mkdir -p {PSTACK_SRC}")
            for part in (".claude-plugin", "pstack"):
                await environment.upload_dir(staged / part, f"{PSTACK_SRC}/{part}")
        finally:
            subprocess.run(["rm", "-rf", str(staged)], check=False)
        await self.exec_as_root(environment, f"chmod -R a+rX {PSTACK_SRC}")
        env = self._claude_env()
        rule = shlex.quote(PSTACK_RULE)
        # The adapter says Claude Code loads ~/.claude/rules/; write it under the config dir too.
        for rules in ('"$CLAUDE_CONFIG_DIR/rules"', '"$HOME/.claude/rules"'):
            await self.exec_as_agent(
                environment, f"mkdir -p {rules} && printf %s {rule} > {rules}/pstack-models.md", env=env,
            )
        claude = 'export PATH="$HOME/.local/bin:$PATH"; ' + REPO + "; claude "
        await self.exec_as_agent(environment, claude + f"plugin marketplace add {PSTACK_SRC}", env=env)
        await self.exec_as_agent(
            environment, claude + f"plugin install pstack@{PSTACK_MARKETPLACE} --scope project", env=env,
        )
        listed = await environment.exec(command=claude + "plugin list --json", env=env)
        await self.exec_as_agent(environment, trust_script(env["CLAUDE_CONFIG_DIR"]))
        await self.exec_as_agent(environment, f"{REPO}; git add -A && git commit -qm 'pstack setup' || true")
        self._meta(pstack_commit=PSTACK_COMMIT, plugins_ok=f"pstack@{PSTACK_MARKETPLACE}" in (listed.stdout or ""))

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        await self._pin_api_hosts(environment)
        if self.FACTORY:
            instruction = f"/factory:start {instruction}"
        elif self.PSTACK:
            instruction = f"{PSTACK_ENTRY} {instruction}"
        try:
            await super().run(instruction, environment, context)
        finally:
            await self._capture(environment)

    async def _capture(self, environment: BaseEnvironment) -> None:
        """Never mask the trial outcome: every failure here is logged and recorded, not raised."""
        try:
            size = await environment.exec(command=CAPTURE, user="root", timeout_sec=300)
            self._meta(patch_bytes=(size.stdout or "").strip(), patch_rc=size.return_code)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(f"patch capture failed: {exc}")
            self._meta(patch_error=str(exc)[:500])
        try:
            logged = await environment.exec(
                command=f"cat {STOP_LOG} 2>/dev/null || true", timeout_sec=30,
            )
            text = (logged.stdout or "").strip()
            self._meta(stop_hook_fired=bool(text), stop_hook_log=text[:2000])
        except Exception as exc:  # noqa: BLE001
            self._meta(stop_hook_fired=False, stop_hook_error=str(exc)[:500])
        if not self.FACTORY:
            return
        kernel = f'{REPO}; python3 {SRC}/plugins/factory/bin/factory --project "$repo"'
        try:
            status = await environment.exec(command=f"{kernel} status", env=self._claude_env(), timeout_sec=120)
            runs = await environment.exec(command=f"{kernel} run list", env=self._claude_env(), timeout_sec=120)
            self._meta(factory_status=_json_or_text(status.stdout), factory_runs=_json_or_text(runs.stdout))
        except Exception as exc:  # noqa: BLE001
            self._meta(factory_status_error=str(exc)[:500])


class FactoryClaude(BaselineClaude):
    FACTORY = True

    @staticmethod
    def name() -> str:
        return "claude-code-factory-bench"


class PstackClaude(BaselineClaude):
    PSTACK = True

    @staticmethod
    def name() -> str:
        return "claude-code-pstack-bench"


def _json_or_text(text: str | None):
    try:
        return json.loads(text or "")
    except json.JSONDecodeError:
        return (text or "")[-4000:]
