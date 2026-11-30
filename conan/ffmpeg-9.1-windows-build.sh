# FFmpeg 9.1 with x265, libaom, zimg and NVIDIA (NVENC/NVDEC/CUVID/CUDA filters).
# Run from an "MSYS2 MinGW 64-bit" shell after windows-setup.sh.
export CONAN_HOME="/c/.c2"
# If conan lives in a Windows Python venv (see windows-setup.sh), point CONAN_VENV at it.
if [ -n "$CONAN_VENV" ]; then export PATH="$CONAN_VENV/Scripts:$PATH"; fi

# Extra conan arguments for this machine, e.g. if Application Control blocks ninja.exe:
#   export CONAN_EXTRA_ARGS='-c tools.cmake.cmaketoolchain:generator="MinGW Makefiles"'
export MSYS2_ARG_CONV_EXCL=""
eval conan install . \
  -pr:h=profiles/msys2-ffmpeg9.1 \
  -pr:b=profiles/msys2-ffmpeg9.1 \
  --output-folder=build-windows \
  -o ffmpeg_version=9.1 \
  --build=missing --deployer=full_deploy \
  "$CONAN_EXTRA_ARGS"
