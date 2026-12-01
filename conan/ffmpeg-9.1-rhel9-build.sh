 conan install . \
  -pr:h=profiles/rhel9-ffmpeg9.1 \
  -pr:b=profiles/rhel9-ffmpeg9.1 \
  --output-folder=build-rhel9 \
  -o ffmpeg_version=9.1 \
  --build=missing \
  --build=type:build \
  -c tools.system.package_manager:mode=install \
  --deployer=full_deploy
  
