#!/usr/bin/env bash
# Build variable fonts from sources/: requires Docker and Python 3.11+ with requirements.txt.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
BOX=titillium-web-variable-build

rm -rf build
mkdir -p build/otf build/fixed fonts/full fonts/lite

echo "== [1/5] Repairing static fonts"
for f in sources/*.ttf; do
    $PY scripts/ttf2otf.py "$f" "build/otf/$(basename "$f" .ttf).otf"
done
$PY scripts/prep.py build/otf build/fixed

echo "== [2/5] Interpolating masters with static-to-variable (Docker)"
docker build -q -t $BOX . >/dev/null
docker rm -f $BOX >/dev/null 2>&1 || true
docker run -d --name $BOX $BOX sleep infinity >/dev/null
trap 'docker rm -f $BOX >/dev/null 2>&1' EXIT

docker cp build/fixed $BOX:/work/fixed
docker cp config/full.json $BOX:/work/full.json
docker cp config/lite.json $BOX:/work/lite.json
docker exec -u root $BOX chown -R node /work

for v in full lite; do
    docker exec -w /work $BOX static-to-variable build --config $v.json
    docker exec -w /work $BOX static-to-variable release --config $v.json
done
docker cp $BOX:/work/build/titilliumwebvariable/release/titilliumwebvariable.ttf build/full.ttf
docker cp $BOX:/work/build/titilliumwebvariablelite/release/titilliumwebvariablelite.ttf build/lite.ttf

echo "== [3/5] Composing glyphs & post-processing"
$PY scripts/compose.py build/full.ttf fonts/full/TitilliumWebVariable.ttf 200,400,600,700,900
$PY scripts/compose.py build/lite.ttf build/lite-composed.ttf 400,600
$PY scripts/flatkern.py build/lite-composed.ttf fonts/lite/TitilliumWebVariableLite.ttf 500

echo "== [4/5] Generating webfont WOFF2 and subsets"
$PY scripts/webfonts.py fonts/full/TitilliumWebVariable.ttf fonts/full/TitilliumWebVariable
$PY scripts/webfonts.py fonts/lite/TitilliumWebVariableLite.ttf fonts/lite/TitilliumWebVariableLite

echo "== [5/5] Verifying against original statics"
$PY scripts/verify.py fonts/full/TitilliumWebVariable.ttf sources
$PY scripts/verify.py fonts/lite/TitilliumWebVariableLite.ttf sources
echo "== Build complete!"

