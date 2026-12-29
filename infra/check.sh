#!/bin/sh
# Use a unique database even when a developer demo is already running.
set -eu
project="support-check-$(date +%s)-$$"
compose() {
  docker compose -p "$project" -f compose.yaml -f compose.test.yaml "$@"
}
trap 'compose down -v --rmi local' EXIT
docker compose config -q
if [ -f evaluation/verify.py ] && [ "${INDEPENDENT_REVIEW_COMPLETE:-no}" = yes ]; then
  python3 -B evaluation/verify.py
fi
compose build test api
compose run --rm test ruff check src migrations tests
compose run --rm test ruff format --check src migrations tests
compose run --rm test mypy src
compose run --rm test sh -ec 'coverage run --branch --source=support -m pytest -q && coverage report --fail-under=90'
compose up -d --wait api worker
compose exec -T api python -c "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8000/ready',timeout=3).status == 204"
