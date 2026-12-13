#!/bin/bash
# H41 runner: one container per trial, --network none, removed after use.
# Usage: run.sh trials.tsv rawdir   (trials.tsv: arm<TAB>task<TAB>trial dir, as judge-agreement/corpus.tsv)
set -u
TRIALS=$1; RAW=$2; HERE=$(cd "$(dirname "$0")" && pwd)
MUT=${MUTDIR:-$RAW/../mutants}
mkdir -p "$RAW" "$MUT"
prev=""
while IFS=$'\t' read -r arm task trial; do
  trial="${trial/#\~/$HOME}"
  name=$(basename "$trial")
  img="ghcr.io/scaleapi/swe-bench_pro-v2:$task"
  if [ -n "$prev" ] && [ "$prev" != "$img" ]; then docker rmi -f "$prev" >/dev/null 2>&1; fi
  prev=$img
  out="$RAW/$arm--$name.txt"
  [ -s "$out" ] && grep -q "@@DONE" "$out" && continue
  rm -rf "$MUT/$name"; python3 -B "$HERE/mutate.py" "$trial/agent/model.patch" "$MUT/$name" >/dev/null
  docker image inspect "$img" >/dev/null 2>&1 || docker pull -q "$img" >/dev/null 2>&1 \
    || docker pull -q --platform linux/amd64 "$img" >/dev/null 2>&1 || { echo "@@PULL_FAIL" > "$out"; continue; }
  docker run --rm --name "h41-planted-$(echo "$name" | tr 'A-Z_' 'a-z-')" --network none --entrypoint bash \
    -v "$trial/agent:/r:ro" -v "$MUT/$name:/m:ro" -v "$HERE/inner.sh:/s/inner.sh:ro" "$img" /s/inner.sh > "$out" 2>&1
  echo "done $arm $name $(grep -c '^@@AGENT' "$out")"
done < "$TRIALS"
[ -n "$prev" ] && docker rmi -f "$prev" >/dev/null 2>&1
echo ALL_DONE
