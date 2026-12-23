#!/bin/bash
# Reproduce an issue of UI_AUDIT.md:  ui_audit/run.sh table/t2.py [case]     (options such as W=folder go in front)
# Runs on a temporary copy of the current code, with example data, a temporary home, and network/pip/browser/keyring blocked
D=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$D"); W=$(mktemp -d /tmp/pasta_ui_audit.XXXX); trap 'rm -rf "$W"' EXIT
mkdir "$W/repo" "$W/shots"; cp -r "$D"/. "$W"/
(cd "$R" && git ls-files -z | rsync -a --from0 --ignore-missing-args --files-from=- ./ "$W/repo/")
PY="$R/.venv/bin/python"; [ -x "$PY" ] || PY=python
cd "$W/$(dirname "$1")" && s=$(basename "$1") && shift
AUDIT_TIMEOUT=${AUDIT_TIMEOUT:-90} PYTHONPATH="$W" "$PY" -u -W ignore "$s" "$@" 2>&1 | grep -vE 'INFO|This plugin'
