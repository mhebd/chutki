#!/bin/sh
# Build dist/chutki_<version>_all.deb. Usage: sh scripts/build_deb.sh [output folder]
set -e
cd "$(dirname "$0")/.."
umask 022
out=${1:-dist}
version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' chutki/__init__.py)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
chmod 755 "$stage"

install -d "$stage/DEBIAN" "$stage/usr/lib/chutki/chutki" "$stage/usr/bin"
install -m 644 chutki/*.py "$stage/usr/lib/chutki/chutki/"
install -m 644 run.py "$stage/usr/lib/chutki/"
install -D -m 644 data/io.github.chutki.svg \
  "$stage/usr/share/icons/hicolor/scalable/apps/io.github.chutki.svg"

install -D -m 644 LICENSE "$stage/usr/share/doc/chutki/copyright"

cat > "$stage/usr/bin/chutki" <<'END'
#!/bin/sh
exec /usr/bin/python3 -B /usr/lib/chutki/run.py "$@"
END
chmod 755 "$stage/usr/bin/chutki"

install -d "$stage/usr/share/applications"
cat > "$stage/usr/share/applications/io.github.chutki.desktop" <<'END'
[Desktop Entry]
Type=Application
Name=Chutki
Comment=Open apps with a snap or a clap
Exec=chutki
Icon=io.github.chutki
Terminal=false
Categories=Utility;
END

cat > "$stage/DEBIAN/control" <<END
Package: chutki
Version: $version
Architecture: all
Maintainer: Chutki project <noreply@github.com>
Depends: python3 (>= 3.12), python3-gi, python3-numpy, gir1.2-adw-1 (>= 1.4), pulseaudio-utils
Section: utils
Priority: optional
Homepage: https://github.com/mhebd/chutki
Description: Open apps with a finger snap or a clap
 Chutki listens to the microphone and opens the app you chose for one or two
 finger snaps, or one to three claps. Audio is never saved or sent anywhere.
END

mkdir -p "$out"
dpkg-deb --build --root-owner-group "$stage" "$out/chutki_${version}_all.deb"
