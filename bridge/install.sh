#!/usr/bin/env bash
# Install the standalone read-only bridge into a private directory.
# No credentials are requested, stored, printed, or written by this script.
set -euo pipefail

BASE_DIR="${ROBOROCK_BASE:-$HOME/.roborock-readonly}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "${BASE_DIR}/maps"
chmod 700 "${BASE_DIR}"
python3 -m venv "${BASE_DIR}/venv"
"${BASE_DIR}/venv/bin/pip" install --quiet --upgrade pip
"${BASE_DIR}/venv/bin/pip" install --quiet -r "${REPO_DIR}/bridge/requirements.txt"

echo "install_ok=1"
echo "private_dir_mode=700"
echo "next_steps=set ROBOROCK_HOST, ROBOROCK_DUID and ROBOROCK_LOCAL_KEY in your shell"
echo "next_steps=run: ${BASE_DIR}/venv/bin/python ${REPO_DIR}/bridge/readonly_bridge.py"
echo "note=binds to 127.0.0.1 by default and implements no write routes"
