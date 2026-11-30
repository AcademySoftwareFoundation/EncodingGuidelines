#!/bin/bash
# Install a Conan FFmpeg build as a rez package (Windows, MSYS2 MinGW64 shell).
# Usage: ./create-windows-rez-package.sh <version> [packages_dir] [deploy_dir]
#   e.g. ./create-windows-rez-package.sh 9.1 /c/dev/packages
#
# Creates <packages_dir>/ffmpeg/<version>/package.py and a platform-windows variant holding:
#   bin/      ffmpeg.exe, ffprobe.exe, plus any MinGW DLLs they still need
#   include/  FFmpeg's headers
#   lib/      FFmpeg's static libraries, plus the static libraries of every dependency, since linking
#             against a static libavcodec needs them all
#   share/licenses/<package>/  license files of FFmpeg and its dependencies
# It refuses to overwrite an existing variant.

set -e

VERSION=${1:?usage: $0 <version> [packages_dir] [deploy_dir]}
PACKAGES_DIR=${2:-/c/dev/packages}
DEPLOY_DIR=${3:-build-windows/full_deploy/host}

FFMPEG_DIR=$(ls -d "$DEPLOY_DIR"/ffmpeg/"$VERSION"/Release/x86_64 2>/dev/null | head -1)
if [ -z "$FFMPEG_DIR" ]; then
    echo "No FFmpeg $VERSION build under $DEPLOY_DIR/ffmpeg/" >&2
    exit 1
fi

PKG_DIR="$PACKAGES_DIR/ffmpeg/$VERSION"
VARIANT_DIR="$PKG_DIR/platform-windows"
if [ -e "$VARIANT_DIR" ]; then
    echo "$VARIANT_DIR already exists; move it aside first if you want to replace it." >&2
    exit 1
fi

echo "Installing FFmpeg $VERSION from $FFMPEG_DIR into $VARIANT_DIR"
mkdir -p "$VARIANT_DIR/bin" "$VARIANT_DIR/lib" "$VARIANT_DIR/share/licenses"

cp "$FFMPEG_DIR"/bin/*.exe "$VARIANT_DIR/bin/"
cp -r "$FFMPEG_DIR/include" "$VARIANT_DIR/include"
cp "$FFMPEG_DIR"/lib/*.a "$VARIANT_DIR/lib/"

# Dependencies: static libraries and licenses.
for dep in "$DEPLOY_DIR"/*/; do
    name=$(basename "$dep")
    for d in "$dep"*/Release/*/; do
        [ -d "$d" ] || continue
        if [ "$name" != "ffmpeg" ]; then
            find "$d" -path "*/lib/*" -name "*.a" -exec cp -n {} "$VARIANT_DIR/lib/" \;
        fi
        if [ -d "$d/licenses" ]; then
            mkdir -p "$VARIANT_DIR/share/licenses/$name"
            cp -r "$d/licenses/." "$VARIANT_DIR/share/licenses/$name/"
        fi
    done
done

# MinGW runtime DLLs the executables still load (none when linked with -static).
for exe in "$VARIANT_DIR"/bin/*.exe; do
    ldd "$exe" | awk '/\/mingw64\/bin\// {print $3}'
done | sort -u | while read -r dll; do
    echo "Copying MinGW dependency: $(basename "$dll")"
    cp "$dll" "$VARIANT_DIR/bin/"
done

if [ ! -f "$PKG_DIR/package.py" ]; then
    cat > "$PKG_DIR/package.py" <<EOF
name = "ffmpeg"
version = "$VERSION"
description = "ffmpeg-$VERSION"
authors = ["sam"]

# List only the platforms whose folder is installed in this repository.
variants = [["platform-windows"]]

def commands():
    env.PATH.prepend("{root}/bin")
    env.CPATH.append("{root}/include")
    env.LIBRARY_PATH.append("{root}/lib")
    env.CMAKE_PREFIX_PATH.append("{root}")
EOF
    echo "Wrote $PKG_DIR/package.py"
else
    echo "Kept existing $PKG_DIR/package.py; add platform-windows to its variants if it is missing."
fi

echo "Done. Try: rez-env ffmpeg==$VERSION -- ffmpeg -version"
