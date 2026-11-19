#!/usr/bin/env bash
# Rebuild the static site, then serve it locally.
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

case "${1:-}" in
  -h|--help)
    echo 'Usage: ./start.sh [port] (default: 8000)'
    echo 'Environment: PRAXIS_PYTHON (default: .venv/bin/python).'
    exit 0 ;;
esac
[[ $# -le 1 ]] || { echo 'Usage: ./start.sh [port]' >&2; exit 2; }
port=${1:-8000}
[[ $port =~ ^[0-9]{1,5}$ ]] && (( 10#$port >= 1 && 10#$port <= 65535 )) || {
  echo 'Port must be between 1 and 65535.' >&2
  exit 2
}
port=$((10#$port))
python_bin=${PRAXIS_PYTHON:-.venv/bin/python}
if ! command -v "$python_bin" >/dev/null; then
  echo 'Python environment missing. Run:' >&2
  echo '  python3 -m venv .venv' >&2
  echo '  .venv/bin/pip install -r requirements.txt' >&2
  exit 1
fi

"$python_bin" generator/build.py
echo "Starting local server: http://localhost:$port (Ctrl+C to stop)"
exec "$python_bin" -m http.server "$port" --bind 127.0.0.1 --directory dist
