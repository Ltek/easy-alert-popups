#!/usr/bin/env bash
# Release Easy Alert Popups: copy the current Easy Alert Card in, set the version, test, commit as LTek, tag.
#   tools/release.sh <version> "summary"      (CHANGELOG.md must already start with "## v<version>")
# The push is separate and needs the user's go:  git push origin main <version>
set -euo pipefail
V="${1:?version, e.g. 2026.11.30.1}"; MSG="${2:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; CARD_SRC=/shared/user/code/easy-alert-card
cd "$ROOT"
grep -m1 '^## v' CHANGELOG.md | grep -qx "## v$V" || { echo "CHANGELOG.md's newest entry must be '## v$V'"; exit 1; }
git rev-parse -q --verify "refs/tags/$V" >/dev/null && { echo "tag $V exists"; exit 1; }
grep -qiE '^(current build|version):' README.md && { echo "README carries a build number"; exit 1; }
# The card: must be committed in its own repo, so the copy is a released build
[ -z "$(git -C "$CARD_SRC" status --porcelain -- easy-alert-card.js easy-alert-card-editor.js)" ] || { echo "the card has uncommitted changes: publish the card first"; exit 1; }
cp "$CARD_SRC/easy-alert-card.js" custom_components/easy_alert_popups/frontend/easy-alert-card.js
cp "$CARD_SRC/easy-alert-card-editor.js" custom_components/easy_alert_popups/frontend/easy-alert-card-editor.js
ED_V=$(grep -m1 -o 'Version: v[0-9.]*' custom_components/easy_alert_popups/frontend/easy-alert-card-editor.js | cut -c11- || true)
CARD_V=$(grep -m1 -o 'Version: v[0-9.]*' custom_components/easy_alert_popups/frontend/easy-alert-card.js | cut -c11-)
python3 - "$V" <<'PY'
import json, re, sys
v = sys.argv[1]
p = "custom_components/easy_alert_popups/manifest.json"; m = json.load(open(p)); m["version"] = v
open(p, "w").write(json.dumps(m, indent=2) + "\n")
p = "custom_components/easy_alert_popups/const.py"; s = open(p).read()
s = re.sub(r'VERSION: Final = "[^"]*"', f'VERSION: Final = "{v}"', s); open(p, "w").write(s)
PY
node --check custom_components/easy_alert_popups/frontend/easy-alert-card.js
node --check custom_components/easy_alert_popups/frontend/easy-alert-popups-loader.js
node --check custom_components/easy_alert_popups/frontend/easy-alert-card-editor.js
sed -i "s|^// Version: v.*|// Version: v$V|" custom_components/easy_alert_popups/frontend/easy-alert-popups-panel.js
node --check custom_components/easy_alert_popups/frontend/easy-alert-popups-panel.js
[ -z "$ED_V" ] || [ "$ED_V" = "$CARD_V" ] || { echo "editor v$ED_V doesn't match card v$CARD_V"; exit 1; }
~/.venvs/easy-alert-popups/bin/python -m pytest -q -p no:logging
git add -A
git -c user.name=LTek -c user.email=1626802+Ltek@users.noreply.github.com commit -q -m "v$V${MSG:+: $MSG}" -m "Bundles Easy Alert Card v$CARD_V."
git tag "$V"
echo "RELEASED easy-alert-popups v$V (card v$CARD_V): push with  git -C $ROOT push origin main $V"
