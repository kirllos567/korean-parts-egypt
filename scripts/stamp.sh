#!/bin/sh
# Adds ?v=<version> to every local script/JSON load so phones and browsers never keep serving an old copy after a deploy.
# Run on the build copy only (the deploy workflow does it with the commit id); usage: sh scripts/stamp.sh <version> [docs-dir]
V="${1:?version}"; D="${2:-docs}"
for f in "$D"/js/*.js "$D"/catalog/admin/js/*.js; do
  sed -i -E "s#(from \"\./[A-Za-z0-9_]+\.js)(\?v=[A-Za-z0-9]+)?\"#\1?v=$V\"#g; s#(import\(\"\./[A-Za-z0-9_]+\.js)(\?v=[A-Za-z0-9]+)?\"\)#\1?v=$V\")#g; s#(fetch\(\"js/strings\.json)(\?v=[A-Za-z0-9]+)?\"#\1?v=$V\"#g" "$f"
done
sed -i -E "s#(src=\"js/app\.js)(\?v=[A-Za-z0-9]+)?\"#\1?v=$V\"#" "$D/index.html" "$D/catalog/admin/index.html"
# Site B: plain scripts and the stylesheet
sed -i -E "s#(\"(\./)?(js/[a-z0-9_]+\.js|css/app\.css|style\.css))(\?v=[A-Za-z0-9]+)?\"#\1?v=$V\"#g" "$D/catalog/index.html" "$D/catalog/admin/index.html" "$D/catalog/js/boot.js"
# Site B2 (design experiment), only while its folder exists
if [ -d "$D/catalog-b2" ]; then
  sed -i -E "s#(\"(\./)?(js/[a-z0-9_]+\.js|style\.css))(\?v=[A-Za-z0-9]+)?\"#\1?v=$V\"#g" "$D/catalog-b2/index.html" "$D/catalog-b2/js/boot.js"
fi
