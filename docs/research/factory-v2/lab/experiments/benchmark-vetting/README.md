# Candidate correctness benchmarks: vetting notes (2026-12-07)

Status: desk research by a web-only agent. Figures marked "per summary" came through a page-summarizing fetch tool and must be checked against the source before they are quoted.


**Bottom line:** EvoClaw (now called SWE-Milestone) is the only one of the six that runs Claude Code out of the box and measures regressions across multi-step evolution. BOBA fits the hypothesis better, but its repo and Docker images were not publicly reachable on 2026-12-07. Every image whose architecture I could check is amd64 only. None of the sources says whether Claude Code in these harnesses can load a plugin or a skills pack, so that is unconfirmed everywhere.

Table figures marked "per summary" came through a page-summarizing fetch tool, not a verbatim read. Cite them as "Table N of the arXiv HTML" and check the numbers before quoting them.

## 1. EvoClaw, now SWE-Milestone (arXiv 2603.13428, ICML 2026)

The paper was renamed in v2–v4. The OpenHands blog still uses "EvoClaw" and links an older repo, Hydrapse/EvoClaw (https://www.openhands.dev/blog/evoclaw-benchmark).

1. **Repo and harness:** https://github.com/DeepCommit-ai/SWE-Milestone has a runnable harness (`uv sync`, then `python scripts/run_all.py --config trial_config.yaml`). The task pipeline is at github.com/DeepCommit-ai/DeepCommit and the data at https://huggingface.co/datasets/DeepCommit-ai/SWE-Milestone-data.
2. **Images:** Docker Hub namespace `hyd2apse` has 122 repos (the README says about 115 images) (https://hub.docker.com/v2/repositories/hyd2apse/). The tags I checked are linux/amd64 only.
   - A go-zero base tag is 0.72 GB and nushell tags are 3.2–3.9 GB (Docker Hub tags API).
   - Per-repo storage across all tags runs from 2.7 GB (ripgrep) to 32 GB (nushell). Expect tens of GB of pulls in total.
3. **License:** code is MIT (repo README). The HF dataset card says MIT.
4. **Tasks:** 98 graded milestones in 7 repos, in Go, TypeScript, Rust, Java and Python (HF card). The paper says 109 dependency edges; the card says 110.
5. **Grading:**
   - Uses fail-to-pass and pass-to-pass tests. A pass-to-pass test is a "regression guard" (HF card).
   - Partial credit: Recall, Precision and their F1 "Score". A milestone counts as resolved only if all its tests pass (paper HTML).
   - Whether the agent can see the grading tests is unconfirmed. The anti-cheat "quarantine" doc covers network and package caches only (docs/quarantine.md).
6. **CLI agents:** built-in claude-code, codex, gemini-cli and openhands. You can add others through "a lightweight adapter". There is no Harbor adapter.
7. **Claude numbers** (Table 2 of the HTML, per summary; averages per evolution range):

   | Agent | Model | Score | Resolve | Cost per range | Time per range |
   |---|---|---|---|---|---|
   | Claude Code | Opus 4.6 | 36.29 | 11.57 | $88 | 2.73 h |
   | Claude Code | Sonnet 4.6 | 29.58 | 5.88 | $69 | 4.41 h |
   | OpenHands | Opus 4.6 | 38.03 | — | — | — |

   Headline: scores fall from over 80% on isolated tasks to 38% in the continuous setting.
8. **Contamination:** the paper says "we cannot fully rule out memorization". There is no held-out split.
9. **Cost per arm:** 7 ranges × 2.7–4.4 h = 19–31 agent-hours, about $4–15 at your rate. The cap is 5 h per repo (`timeout: 18000`), so at most $18. Model spend is the real cost: about $500 per full run for Opus 4.5 (paper), and about $620 for Claude Code with Opus 4.6 (7 × $88).

## 2. BOBA-Bench (arXiv 2611.02207, Amazon)

1. **Repo:** the paper (§5.5) points to https://github.com/amazon-agi/BOBA-bench for the specs, hidden contracts, sealed images, trajectories and grader.
   - On 2026-12-07 the repo, the author fork, the raw README and the GitHub API all returned 404.
   - The Docker Hub namespace `bobabench` has 0 repos.
   - The harness is therefore unconfirmed. A search summary claimed Apache-2.0 and `docker.io/bobabench` images; I could not confirm either, so treat both as unverified.
2. **Images:** one sealed offline image per chain, pinned by digest (paper). Registry, size and architecture are unconfirmed.
3. **License:** not stated in the paper. Source repos keep their own licenses (Ethics statement, PDF p.11).
4. **Tasks:** 280 chains of 20 requests (5,600 requests) from 140 Python-only repos (§3, §6).
5. **Grading:**
   - Hidden fail-to-pass and pass-to-pass tests: "a contract the agent does not see". The agent gets only the spec, the repo and a submit tool.
   - Metrics are pass@1 over 8 attempts, strict pass@1 and regression rate. There is no partial credit (https://arxiv.org/html/2611.02207v1).
   - Specs are written by a model from the test diff and are not yet human-reviewed (§6).
6. **CLI agents:** the harness is mini-swe-agent 2.4.6. A scaffold check with Codex CLI, the OpenHands SDK and pi completed no more chains. There is no stated Claude Code or Harbor support.
7. **Claude numbers** (Table 2, per summary):

   | Model | pass@1 | Regression rate |
   |---|---|---|
   | Opus 5.5 | 66.7 | 22.9 |
   | Opus 5 | 61.6 | — |
   | Fable 5 | 51.5 | — |
   | Opus 4.8 | 39.2 | — |

   - One external "verification failed" message plus one repair round lifts mean chain completion from 51% to 59% (abstract). The gain is +7.1 for Opus 5.5 and +8.9 for Opus 5 (Fig. 1).
   - Claude Code itself was not evaluated.
8. **Contamination:** tests are hidden. A memorization probe found that Claude models reproduce 14–19% of sampled change blocks almost verbatim, but they do not complete those chains measurably more often (§6).
9. **Cost per arm:** not computable, because only a 2 h tool-execution cap per chain is published. Assuming 1–3 h per chain gives 280–840 h, about $56–420 per attempt, times 8 for the paper's protocol.

## 3. SWE-CI (arXiv 2603.03823)

1. **Repo and harness:** https://github.com/SKYLENAGE-AI/SWE-CI has a runnable harness (`python -m swe_ci.evaluate`). Its clone instructions point to Loong-Chan/SWE-CI.
2. **Images:** a pre-built Docker environment ships per sample (paper). The dataset needs about 50 GB (README). The HF dataset (huggingface.co/datasets/skylenage/SWE-CI) returned 401, so it is gated or private. Registry and architecture are unconfirmed.
3. **License:** repo is Apache-2.0. The data license is unconfirmed.
4. **Tasks:** 100 tasks from 68 Python repos. Each spans on average 233 days and 71 commits (https://arxiv.org/html/2603.03823v4).
5. **Grading:**
   - Scored on the target commit's tests. Normalized change runs from -1 to 1, and EvoScore is a future-weighted mean of it, so there is partial credit. The paper also reports zero-regression rate and solved rate.
   - **The agent can see the tests:** the Architect prompt gives read access to `/app/code/tests/` and the non-passed list (paper).
6. **CLI agents:** iFlow CLI only, in a dual Architect/Programmer protocol with an OpenAI-compatible endpoint. There is no Claude Code or Harbor support.
7. **Claude numbers:** shown only in figures. The text says Claude Opus holds a "commanding lead", and the two Opus models are the only ones above 0.5 zero-regression rate.
8. **Contamination:** not discussed.
9. **Cost per arm:** about 48 h with 16 workers is about 768 worker-hours, so $154–384 as an upper bound, and that figure is for iFlow. The experiments used over 10B tokens across 18 models.

## 4. LHAW (arXiv 2602.10525, Scale AI)

1. **Repo and harness:** https://github.com/scaleapi/lhaw has a runnable harness (`run_swebench_example.sh` and others). The data is at https://huggingface.co/datasets/ScaleAI/lhaw.
2. **Images:** each trial uses 2 containers needing about 4–8 GB. The SWE-Bench Pro subset needs Modal (README).
   - Linking it to the `jefzda/sweap-images` repo is my inference. That repo has 1,002 amd64 tags of 0.5–2.3 GB (Docker Hub tags API).
3. **License:** code is MIT and data is CC BY 4.0 (README, HF).
4. **Tasks:** 285 variants. Only 100 variants (from 75 tasks) come from SWE-Bench Pro. The other 85 are TheAgentCompany and 100 are MCP-Atlas (repo).
5. **Grading:** on SWE-Bench Pro, fail-to-pass tests serve as checkpoints and pass-to-pass tests must keep passing. Partial credit comes from checkpoint % and pass@3 (paper). Whether the agent can see the tests is unconfirmed.
6. **CLI agents:** a SWE-agent fork for SWE-Bench Pro and OpenHands for TheAgentCompany. Custom CLI agents are not documented, and there is no Harbor adapter for LHAW.
   - Harbor does have a `swebenchpro` adapter (https://github.com/harbor-framework/adapters/tree/main/src). Porting LHAW's prompts onto it is my idea and is untested.
7. **Claude numbers:** on SWE-Bench Pro with Sonnet 4.5, pass@3 is 96.0 at baseline, 79.0 underspecified and 79.0 with ask_user. Checkpoint accuracy is 87.6 then 63.2, and +4.9 with ask_user, which I derived as 68.1 (https://arxiv.org/html/2602.10525v2).
8. **Contamination:** none stated.
9. **Cost per arm:** not published. Assuming 300 runs at 0.5–1 h gives 150–300 h, about $30–150.

## 5. NoCode-bench Verified, now Doc2Feat-Bench Verified (arXiv 2507.18130, ASE 2026)

1. **Repo and harness:** https://github.com/Doc2Feat-bench/Doc2Feat-bench has an eval script (`evaluation/eval.py`). It scores a predictions JSON of patches; it does not include an agent runner.
2. **Images:** `nocodebench/nocode-bench` on Docker Hub has 10 per-repo images, all linux/amd64, 1.0–3.3 GB each (Docker Hub tags API).
3. **License:** code is MIT (repo). The data license is unconfirmed.
4. **Tasks:** 114 Verified tasks out of 634, from 10 Python repos (paper).
5. **Grading:** fail-to-pass and pass-to-pass tests decide success. FV-Micro and FV-Macro give partial credit as the share of fail-to-pass tests passed (https://arxiv.org/html/2507.18130v4). Whether the agent can see the tests is unconfirmed.
6. **CLI agents:** any agent that emits patches fits the predictions interface. The Harbor adapter PR #3368 was closed as work in progress with zero runs (https://github.com/harbor-framework/harbor/pull/3368).
7. **Claude numbers:** Claude 4 Sonnet scores 28.07% with Agentless and 25.44% with OpenHands on Verified (paper). There is no Claude Code result.
8. **Contamination:** PR numbers and URLs are masked, and tasks are capped at PRs before 2024-08-15. The authors still list leakage as a threat.
9. **Cost per arm:** OpenHands uses about 1.15M tokens per task (paper). Time is not published; assuming 0.25–0.5 h per task gives 28–57 h, about $6–29.

## 6. FeatBench (arXiv 2509.22237)

1. **Repo and harness:** https://github.com/THU-Agent/FeatBench has a runnable harness (`docker_agent.runner`). There is also a merged Harbor adapter (https://github.com/harbor-framework/harbor/tree/main/adapters/featbench).
2. **Images:** prebuilt images are on GHCR as `featbench_<repo>:<id>`. Architecture and size are unconfirmed.
3. **License:** code is MIT (repo). The HF fork (PGCodeLLM) is MIT, and the Harbor adapter is Apache-2.0.
4. **Tasks:** 157 tasks from 27 repos per the abstract, versus 156 instances from 25 repos per the Harbor adapter. Mostly Python.
5. **Grading:**
   - Ground-truth tests "are withheld from the agent".
   - Each task averages about 2.2 fail-to-pass tests and about 1,692 pass-to-pass tests. Resolution is all-or-nothing (https://arxiv.org/html/2509.22237v2).
   - Specs are natural language only, with no code hints.
   - Harbor notes some bad instances: tox-3534, mcp python-sdk-699 and xarray.
6. **CLI agents:** Harbor's pre-integrated agents include `claude-code` (https://docs.harborframework.com/agents/pre-integrated-agents). The HF card example is `harbor run --path datasets/featbench --agent claude-code` (https://huggingface.co/datasets/PGCodeLLM/FeatBench).
7. **Claude numbers:** none.
8. **Contamination:** an "evolving" pipeline is meant to refresh every 6 months. Rates were stable across creation periods (paper).
9. **Cost per arm:** Trae-agent uses about 2M tokens per task. Assuming 0.25–0.5 h per task gives 39–78 h, about $8–39.

## Ranking for the 3-arm test

The hypothesis is that verification helps most on regressions across multi-step evolution and on vague specs.

1. **SWE-Milestone (EvoClaw):** best match that runs today.
   - Built-in Claude Code, a persistent codebase, and Precision/pass-to-pass directly measure regressions. Published Claude Code baselines exist.
   - Statistical power is weak: 7 itineraries, ±29.8 pp 95% CI per BOBA's Table 1.
   - About $600 of model spend per arm, roughly $1,800 for 3 arms.
   - Plugin injection and test visibility both need checking.
2. **BOBA-Bench:** best fit on paper.
   - Hidden tests, chained requests, and verification is the variable it measures. 280 chains give ±5.8 pp.
   - Currently unreachable, and it would need a Claude Code adapter for mini-swe-agent. Move it to first if the release goes live.
3. **FeatBench via Harbor:** cheapest power with Claude Code ready today.
   - Hidden tests, about 1,692 pass-to-pass tests per task, and specs with no code hints.
   - Single-step only, so it says nothing about evolution. Exclude the known bad instances.
4. **LHAW, SWE-Bench Pro subset:** the only controlled test of vague specs.
   - Needs Modal and a SWE-agent fork, or a port of its 100 variants onto Harbor's `swebenchpro` adapter. That port is unbuilt.
5. **Doc2Feat Verified:** easy patch-in interface, but single-step with 114 tasks and specs taken from documentation diffs.
6. **SWE-CI:** least suitable.
   - Grading tests are visible to the agent, which removes the contrast with the verification arm.
   - Its harness only drives iFlow in a fixed two-agent protocol, the data is gated, and a run takes about 48 h.

A practical mix would be SWE-Milestone for multi-step regressions, FeatBench-Harbor for statistical power, and LHAW's underspecified SWE-Bench Pro variants for vague specs, with BOBA swapped in if it is released.

I wrote no files and started no processes; the fetch tool saved a copy of the BOBA PDF in this session's tool-results directory.