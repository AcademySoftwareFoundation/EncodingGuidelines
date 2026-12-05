# Measurement scripts

Standalone scripts that measure what FFmpeg does, once per FFmpeg version. The results are summarized in
[FFmpegChanges.md](../FFmpegChanges.md).

```console
python tests/colour_flags_matrix.py --label 9.0     # once per FFmpeg version
python tests/colour_flags_matrix.py --summarize     # tests/colour-flags-matrix/summary.md
python tests/rgb2ycbcr_accuracy.py --label 9.0
python tests/rgb2ycbcr_accuracy.py --summarize
```

Each script measures whichever `ffmpeg` is on the `PATH` (or `FFMPEG_BIN` and `FFPROBE_BIN`). Run it once per
FFmpeg version with `--label`, then `--summarize` combines the runs into the script's `summary.md`. With a rez
setup that has an `ffmpeg-<version>` package per version, `--rez 6.0 7.0 ...` does both. The scripts need numpy
and the OpenImageIO Python bindings (`requirements.txt`).
