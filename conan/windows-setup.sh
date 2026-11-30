pacman -S --noconfirm --needed mingw-w64-x86_64-gdb mingw-w64-x86_64-make
pacman -S --noconfirm --needed mingw-w64-x86_64-python-pip mingw-w64-x86_64-ninja
pacman -S --noconfirm --needed mingw-w64-x86_64-nasm
pacman -S --noconfirm --needed base-devel
pacman -S --noconfirm --needed mingw-w64-x86_64-gcc mingw-w64-x86_64-cmake
# clang compiles FFmpeg's CUDA filters (scale_cuda, overlay_cuda, ...) for the NVIDIA build.
pacman -S --noconfirm --needed mingw-w64-x86_64-clang
export CONAN_HOME="/c/.c2"

# If Windows Application Control blocks MSYS2's Python, install conan in a venv made with the
# Windows Python instead (python -m venv C:\dev\conan-venv; then pip install conan in it)
# and set CONAN_VENV=/c/dev/conan-venv before sourcing this script.
if [ -n "$CONAN_VENV" ]; then
  export PATH="$CONAN_VENV/Scripts:$PATH"
else
  pip install conan
fi
cd recipes/ffmpeg/all
conan export . --name ffmpeg --version 8.1
conan export . --name ffmpeg --version 9.1
cd ../../opencolorio/all
conan export . --name opencolorio --version 2.5.1
cd ../../libvmaf/all
conan export . --name libvmaf --version 3.0.0
cd ../../..
# Local recipes that FFmpeg 9.1 needs (newer than, or not on, ConanCenter).
conan export recipes/libx265/all --name libx265 --version 3.6
conan export recipes/libx265/all --name libx265 --version 4.2
conan export recipes/libsvtav1/all --name libsvtav1 --version 3.1.2
conan export recipes/openapv/all --name openapv --version 0.2.1.0
conan export recipes/openapv/all --name openapv --version 0.2.0.4
conan export recipes/libplacebo/all --name libplacebo --version 7.387.0
