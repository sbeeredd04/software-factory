#!/bin/bash
# H17 runner: one container per trial, --network none, removed after use. Usage: run.sh corpus.tsv rawdir
set -u
CORPUS=$1; RAW=$2; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$RAW"
prev=""
while IFS=$'\t' read -r arm task trial; do
  trial="${trial/#\~/$HOME}"  # corpus stores paths relative to ~ to keep home paths out of git
  img="ghcr.io/scaleapi/swe-bench_pro-v2:$task"
  if [ "$prev" != "" ] && [ "$prev" != "$img" ]; then docker rmi -f "$prev" >/dev/null 2>&1; fi
  prev=$img
  out="$RAW/$arm--$(basename "$trial").txt"
  [ -s "$out" ] && grep -q "@@DONE" "$out" && continue
  docker image inspect "$img" >/dev/null 2>&1 || docker pull -q "$img" >/dev/null 2>&1 || docker pull -q --platform linux/amd64 "$img" >/dev/null 2>&1 || { echo "@@PULL_FAIL" > "$out"; continue; }
  docker run --rm --name "h17-judge-$(basename "$trial" | tr 'A-Z' 'a-z')" --network none --entrypoint bash \
    -v "$trial/agent:/r:ro" -v "$HERE/inner.sh:/s/inner.sh:ro" "$img" /s/inner.sh > "$out" 2>&1
  echo "done $arm $task $(grep -c @@ "$out")"
done < "$CORPUS"
[ -n "$prev" ] && docker rmi -f "$prev" >/dev/null 2>&1
echo ALL_DONE
