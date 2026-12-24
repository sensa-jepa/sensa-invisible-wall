#!/usr/bin/env bash
set -euo pipefail
export PIP_DISABLE_PIP_VERSION_CHECK=1
python -I -B verification/fetch.py
python -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.12.1+cpu torchvision==0.27.1+cpu
python -m pip install -r verification/requirements.txt
python -m pip install --no-deps ogbench==1.2.1 dm-control==1.0.36
rev=$(python -I -c 'import json; print(json.load(open("verification/protocol.json"))["simulator_revision"])')
if [ ! -e H-JEPA ]; then
  git init -q H-JEPA
  git -C H-JEPA fetch --quiet --depth 1 https://github.com/kevinghst/H-JEPA.git "$rev"
  git -C H-JEPA checkout --quiet --detach FETCH_HEAD
fi
test "$(git -C H-JEPA rev-parse HEAD)" = "$rev"
python -I -B verification/check.py
