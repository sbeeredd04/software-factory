# One interpreter for the sstack command

Each call to the old launcher started Python and immediately replaced it with another Python process. Running the canonical factory entry point in the first interpreter removes that second startup. The entry point still chooses a compatible interpreter when needed.

On one machine running Python 3.11.15, the new launcher was faster in **117 of 144 pairs**. The median of the paired savings was **18.81 ms**. The median percentage saving was **8.13%**. Across all commands the medians were 241.69 ms and 225.78 ms. These are different statistics. The usage error's 90th percentile rose by 0.44 ms.

| Command | Pairs faster with the new launcher | Median saving |
| --- | ---: | ---: |
| Help | 22/24 | 23.28 ms |
| Invalid option for improve | 20/24 | 18.05 ms |
| Unknown ticket | 19/24 | 19.08 ms |
| Next task | 21/24 | 17.42 ms |
| Work status | 15/24 | 11.46 ms |
| Improvement brief | 20/24 | 20.98 ms |

## What we measured

We copied the same kernel into two local directories and changed only the launcher. We used an empty repository for help and invalid usage, and a repository with an active run for the other commands. Each invocation started a new process. The clock included launch and output capture. Bytecode writes were disabled. Each command had two warmup pairs followed by 24 measured pairs. We alternated which launcher ran first and rotated the command order. We kept all measured pairs. Other work ran on the machine at the same time.

We required identical output, errors, exit codes and unchanged project state, one Python startup instead of two, and a positive median paired saving for each command. Each condition held. A separate interpreter probe counted launches. A simulated older Python still selected the newer interpreter. These observations predate integration with the high-tier approval change. They do not measure task completion, model tokens or native editor startup.

Run `python3 -B docs/paper/research/startup/replay.py` to recompute the table from [recorded pairs](starts.jsonl). Negative pair numbers denote warmups. The [regression tests](../../../../tests/test_sstack_startup.py) check startup count and fallback without timing assertions.
