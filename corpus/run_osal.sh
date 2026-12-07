#!/usr/bin/env bash
# H5 corpus run on NASA OSAL (public, Apache-2.0). Clone goes to a scratch dir and is treated as
# untrusted data: it is only preprocessed/parsed; the only thing executed is our generated harness
# calling a single analysed function. Usage: bash corpus/run_osal.sh [SCRATCH_DIR] [COMMIT]
set -euo pipefail
S=${1:-/tmp/proofline-corpus}; COMMIT=${2:-07c1687128c7a372633650eb9c21145ebf01bd8d}
HERE=$(cd "$(dirname "$0")/.." && pwd); O=$S/osal
mkdir -p "$S"
[ -d "$O/.git" ] || git clone -q https://github.com/nasa/osal.git "$O"
git -C "$O" fetch -q --depth 1 origin "$COMMIT" 2>/dev/null || true
git -C "$O" checkout -q "$COMMIT"
cd "$HERE"; mkdir -p out
python3 -c "from mcdc.corpus import configure_file; configure_file('$O/osconfig.h.in', '$O/default_config.cmake', '$S/gen/osal/osconfig.h', {'CMAKE_SHARED_LIBRARY_SUFFIX': '.so'})"
python3 -m mcdc.corpus --root "$O" --name nasa/osal \
  --src 'src/os/shared/src/*.c' --src 'src/os/posix/src/*.c' --src 'src/os/portable/*.c' \
  --src 'src/bsp/shared/src/*.c' --src 'src/bsp/generic-linux/src/*.c' \
  -I "$S/gen/osal" -I src/os/inc -I src/os/shared/inc -I src/os/posix/inc -I src/bsp/shared/inc -I src/bsp/generic-linux/src \
  -D _LINUX_OS_ -D _POSIX_OS_ \
  --json out/corpus_osal.json --md out/corpus_osal.md
