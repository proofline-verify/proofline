#!/bin/bash
# Clean-room check of the README install + first result, timed, on a fresh Ubuntu 24.04 container.
#   scripts/cleanroom.sh                      # installs from GitHub main
#   SPEC='proofline @ git+file:///src@BRANCH' scripts/cleanroom.sh   # a local branch (repo mounted at /src)
# BASE overrides the image (e.g. one preconfigured for a proxy). Pass criterion: first result within 300 s.
set -euo pipefail
BASE=${BASE:-ubuntu:24.04}
SPEC=${SPEC:-git+https://github.com/proofline-verify/proofline}
here=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm --network host -e SPEC="$SPEC" -v "$here:/src:ro" "$BASE" bash -euo pipefail -c '
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q >/dev/null && apt-get install -y -q python3 >/dev/null   # present on a desktop install
  t0=$(date +%s)
  # README "Install", verbatim except sudo (root in the container) and a non-interactive apt
  apt-get install -y -q git clang cbmc pipx >/dev/null && pipx install -q "$SPEC" && pipx ensurepath >/dev/null
  export PATH=$HOME/.local/bin:$PATH
  git config --global --add safe.directory "*"
  proofline doctor
  # a two-commit repository with one behaviour change and one equivalent rewrite
  mkdir /tmp/r && cd /tmp/r && git init -q && git config user.email t@t && git config user.name t
  printf "int lim(int a) { return a < 750; }\nint inc(int x) { return x + 1; }\n" > a.c && git add a.c && git commit -qm base
  printf "int lim(int a) { return a <= 750; }\nint inc(int x) { return 1 + x; }\n" > a.c && git commit -qam change
  set +e; proofline check --base HEAD~1 --head HEAD | tee /tmp/out; rc=$?; set -e
  t=$(( $(date +%s) - t0 ))
  grep -q "| different | \`a=750\`" /tmp/out && grep -q "inc\` | proven" /tmp/out && [ $rc -eq 1 ] \
    || { echo "FAIL: unexpected report"; exit 1; }
  echo "time to first result: ${t}s"; [ $t -le 300 ] || { echo "FAIL: over 300 s"; exit 1; }'
