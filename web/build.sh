#!/usr/bin/env bash
# Builds the browser version into _site/. Needs python3 and npm.
set -euo pipefail

PYODIDE=314.0.8
XTERM=6.0.0
XTERM_FIT=0.11.0
XTERM_WEBGL=0.19.0
COI=0.1.7

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
out="$root/_site"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

rm -rf "$out"
mkdir -p "$out/vendor/pyodide" "$out/vendor/xterm"
cp "$root"/web/index.html "$root"/web/style.css "$root"/web/app.js "$root"/web/worker.js "$out/"

(cd "$work" && npm pack --silent "pyodide@$PYODIDE" "@xterm/xterm@$XTERM" \
    "@xterm/addon-fit@$XTERM_FIT" "@xterm/addon-webgl@$XTERM_WEBGL" "coi-serviceworker@$COI" >/dev/null)
for tgz in "$work"/*.tgz; do
    mkdir -p "${tgz%.tgz}" && tar xzf "$tgz" -C "${tgz%.tgz}"
done
cp "$work"/pyodide-*/package/{pyodide.mjs,pyodide.asm.mjs,pyodide.asm.wasm,python_stdlib.zip,pyodide-lock.json} \
    "$out/vendor/pyodide/"
cp "$work"/xterm-xterm-*/package/lib/xterm.mjs "$work"/xterm-xterm-*/package/css/xterm.css \
    "$work"/xterm-addon-fit-*/package/lib/addon-fit.mjs \
    "$work"/xterm-addon-webgl-*/package/lib/addon-webgl.mjs "$out/vendor/xterm/"
cp "$work"/coi-serviceworker-*/package/coi-serviceworker.min.js "$out/coi-serviceworker.js"

# The game runs from the same files as the terminal install, so the site can't drift.
python3 - "$root" "$out/app.zip" <<'PY'
import sys, zipfile
from pathlib import Path
root, target = Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
    for path in [root / "GUIDE.md", root / "dojo/dojo.py", *sorted((root / "dojo/content").rglob("*"))]:
        if path.is_file():
            bundle.write(path, path.relative_to(root).as_posix())
PY

commit=${GITHUB_SHA:-$(git -C "$root" rev-parse HEAD 2>/dev/null || echo local)}
printf '{"commit": "%s"}\n' "$commit" > "$out/version.json"
echo "built $out"
