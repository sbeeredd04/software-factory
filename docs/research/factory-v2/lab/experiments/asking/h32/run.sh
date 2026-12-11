#!/bin/bash
# usage: run.sh <runs csv> <prompt file> <out name>
set -euo pipefail
J=<h32>; NAME=h32-judge-$$
export CLAUDE_CODE_OAUTH_TOKEN="$(grep -E '^CLAUDE_CODE_OAUTH_TOKEN=' <repo>/.env | head -1 | cut -d= -f2- | tr -d '"')"
python3 -B $J/build_in.py <lab-repo> <scratch>/h31 $J/in-$3.jsonl "$1"
docker run -d --rm --name $NAME --env CLAUDE_CODE_OAUTH_TOKEN --env JUDGE_MODEL="${JUDGE_MODEL:-claude-haiku-5-5}" localhost/factory-bench:dev sleep infinity >/dev/null
trap 'docker rm -f $NAME >/dev/null 2>&1 || true' EXIT
docker exec -u root $NAME mkdir -p /judge
docker cp $J/judge_in.py $NAME:/judge/; docker cp $J/in-$3.jsonl $NAME:/judge/in.jsonl; docker cp "$2" $NAME:/judge/prompt.txt
docker exec -u root $NAME chown -R bench:bench /judge
docker exec -u bench -w /judge $NAME python3 judge_in.py in.jsonl prompt.txt out.jsonl
docker cp $NAME:/judge/out.jsonl $J/out-$3.jsonl
