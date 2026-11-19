#!/usr/bin/env bash
# Build and deploy the static site to Strato over SFTP.
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
python_bin=${PRAXIS_PYTHON:-.venv/bin/python}
exec "$python_bin" deploy/strato.py "$@"
