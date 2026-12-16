#!/usr/bin/env bash
# Release Easy Alerts & Popups: set the versions, test, commit as LTek, tag.
#   tools/release.sh <version> "summary"      (CHANGELOG.md must already start with "## v<version>")
# The push is separate and needs the user's go:  git push origin main <version>
# Easy Alert Card's source lives here (custom_components/easy_alerts/frontend/easy-alert-card.js + the editor) since
# 2026-12-06. When either changed since the last release, the card gets a new version: today's date and its next build
# number (its own counter, continuing from the old card repo's).
set -euo pipefail
V="${1:?version, e.g. 2026.11.30.1}"; MSG="${2:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; FE=custom_components/easy_alerts/frontend; TESTS=/shared/user/code/_tests
cd "$ROOT"
grep -m1 '^## v' CHANGELOG.md | grep -qx "## v$V" || { echo "CHANGELOG.md's newest entry must be '## v$V'"; exit 1; }
git rev-parse -q --verify "refs/tags/$V" >/dev/null && { echo "tag $V exists"; exit 1; }
grep -qiE '^(current build|version):' README.md && { echo "README carries a build number"; exit 1; }
LAST=$(git describe --tags --abbrev=0 2>/dev/null || true)
CARD_V=$(grep -m1 -o 'Version: v[0-9.]*' $FE/easy-alert-card.js | cut -c11-)
CARD_FILES="$FE/easy-alert-card.js $FE/easy-alert-card-body.js $FE/easy-alert-card-editor.js"
# The designs file (made by tools/designs/make_preview.py) counts as part of the card: it must be up to date
python3 tools/designs/make_preview.py >/dev/null
CHANGED="$CARD_FILES $FE/easy-alert-designs.js"
if [ -n "$LAST" ] && { ! git diff --quiet "$LAST" -- $CHANGED || [ -n "$(git ls-files --others --exclude-standard -- $CHANGED)" ]; }; then
  CARD_V="$(date -u +%Y.%m.%d).$(( ${CARD_V##*.} + 1 ))"
  for f in $CARD_FILES; do
    sed -i -E "s|^// Version: v[0-9.]+|// Version: v$CARD_V|; s|^const CARD_VERSION = \"[0-9.]+\";|const CARD_VERSION = \"$CARD_V\";|" "$f"
  done
  echo "card changed: now v$CARD_V"
fi
for f in easy-alert-card-editor.js easy-alert-card-body.js; do
  FV=$(grep -m1 -o 'Version: v[0-9.]*' $FE/$f | cut -c11-)
  [ "$FV" = "$CARD_V" ] || { echo "$f v$FV doesn't match card v$CARD_V"; exit 1; }
done
for f in $FE/easy-alert-card.js $FE/easy-alert-card-editor.js; do
  grep -q "^const CARD_VERSION = \"$CARD_V\";" "$f" || { echo "$f: CARD_VERSION isn't $CARD_V"; exit 1; }
done
python3 - "$V" <<'PY'
import json, re, sys
v = sys.argv[1]
p = "custom_components/easy_alerts/manifest.json"; m = json.load(open(p)); m["version"] = v
open(p, "w").write(json.dumps(m, indent=2) + "\n")
p = "custom_components/easy_alerts/const.py"; s = open(p).read()
s = re.sub(r'VERSION: Final = "[^"]*"', f'VERSION: Final = "{v}"', s); open(p, "w").write(s)
PY
sed -i "s|^// Version: v.*|// Version: v$V|" $FE/easy-alerts-panel.js
for f in easy-alert-card.js easy-alert-card-body.js easy-alert-designs.js easy-alert-card-editor.js easy-alerts-loader.js easy-alerts-panel.js; do node --check $FE/$f; done
# The card: load probe (a module-scope error passes node --check but draws a blank card) and its tests
( cd $FE && timeout 60 node $TESTS/easyalert-probe.mjs easy-alert-card.js \
    && timeout 60 node $TESTS/easyalert-probe.mjs easy-alert-card-body.js easy-alert-card eac-card-proxy \
    && timeout 60 node $TESTS/easyalert-probe.mjs easy-alert-card-editor.js easy-alert-card-editor )
for t in easyalert-rules easyalert-coexist easyalert-overlay-card easyalert-wake-push easyalert-split; do
  timeout 300 node $TESTS/$t.test.mjs > /tmp/eap-$t.log 2>&1 || { tail -20 /tmp/eap-$t.log; echo "card test $t failed"; exit 1; }
  tail -1 /tmp/eap-$t.log; rm -f /tmp/eap-$t.log
done
timeout 60 node tests/ring-starter.test.mjs | tail -1 || { echo "doorbell starter test failed"; exit 1; }
# The rule engines: the card's decides the parity cases, the integration's Python one must agree (tests/test_engine.py)
( cd $TESTS && TZ=UTC timeout 60 node easyalert-parity.mjs )
~/.venvs/easy-alert-popups/bin/python -m pytest -q -p no:logging
find . -name __pycache__ -prune -exec rm -rf {} +; rm -rf .pytest_cache
git add -A
git -c user.name=LTek -c user.email=1626802+Ltek@users.noreply.github.com commit -q -m "v$V${MSG:+: $MSG}" -m "Easy Alert Card v$CARD_V."
git tag "$V"
echo "RELEASED easy-alert-popups v$V (card v$CARD_V): push with  git -C $ROOT push origin main $V"
