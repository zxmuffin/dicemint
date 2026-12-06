#!/bin/sh
# Build a .deb with dpkg-deb only. Needs no network and no fpm.
# Version is read from dicemint_core.__version__, so control never drifts.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/dicemint_core.py" | tr -d '\r')
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
PREFIX="$STAGE/usr/lib/dicemint"
mkdir -p "$PREFIX" "$STAGE/usr/bin" "$STAGE/usr/share/applications" \
         "$STAGE/usr/share/metainfo" "$STAGE/usr/share/doc/dicemint" \
         "$STAGE/usr/share/icons/hicolor/256x256/apps" \
         "$STAGE/usr/share/icons/hicolor/128x128/apps" \
         "$STAGE/usr/share/icons/hicolor/64x64/apps" "$STAGE/DEBIAN"
cp "$ROOT"/*.py "$PREFIX/"
cp "$ROOT/README.md" "$PREFIX/"
cp "$ROOT/packaging/io.github.zxmuffin.dicemint.desktop" "$STAGE/usr/share/applications/"
cp "$ROOT/packaging/io.github.zxmuffin.dicemint.metainfo.xml" "$STAGE/usr/share/metainfo/"
cp "$ROOT/packaging/copyright" "$STAGE/usr/share/doc/dicemint/copyright"
cp "$ROOT/LICENSE" "$ROOT/THIRD_PARTY_NOTICES.md" "$STAGE/usr/share/doc/dicemint/"
cp "$ROOT/packaging/postinst" "$STAGE/DEBIAN/postinst"
cp "$ROOT/packaging/postrm" "$STAGE/DEBIAN/postrm"
cp "$ROOT/icon256.png" "$STAGE/usr/share/icons/hicolor/256x256/apps/dicemint.png"
cp "$ROOT/icon128.png" "$STAGE/usr/share/icons/hicolor/128x128/apps/dicemint.png"
cp "$ROOT/icon64.png" "$STAGE/usr/share/icons/hicolor/64x64/apps/dicemint.png"
cp "$ROOT/icon256.png" "$PREFIX/"  # runtime window icon, see ICON_PNG_PATH
sed "s/^Version:.*/Version: $VERSION/" "$ROOT/packaging/control" \
    > "$STAGE/DEBIAN/control"
printf '#!/bin/sh\nexec python3 /usr/lib/dicemint/dicemint_gui.py "$@"\n' \
    > "$STAGE/usr/bin/dicemint"
find "$STAGE" -type d -exec chmod 0755 {} +
find "$STAGE" -type f -exec chmod 0644 {} +
chmod 0755 "$STAGE/usr/bin/dicemint" "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"
dpkg-deb --root-owner-group --build "$STAGE" \
    "$ROOT/dicemint_${VERSION}_all.deb"
echo "Done: $ROOT/dicemint_${VERSION}_all.deb"
