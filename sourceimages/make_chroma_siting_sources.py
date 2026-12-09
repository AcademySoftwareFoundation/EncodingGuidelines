"""
Generate 4:2:2 and 4:2:0 versions of chroma_siting_chart.png with known chroma siting, for testing where
FFmpeg assumes the chroma is when it decodes to RGB (enctests/test_configs/decode_siting_tests.yml).

The conversion is done here in numpy, not with FFmpeg: BT.709 limited range, 10-bit, with each chroma sample
taken from the full resolution chroma (lightly blurred, sigma 0.8 luma samples) at exactly its sited
position. The planes are then stored losslessly as FFV1 in MKV, whose ChromaSitingHorz/Vert elements carry
the chroma location tag through to FFmpeg's decoded frames. The untagged files have co-sited (left) chroma
and no chroma location.

  chroma_siting_chart-yuv420p10-left.mkv      4:2:0, co-sited horizontally, centred vertically (H.264 default)
  chroma_siting_chart-yuv420p10-center.mkv    4:2:0, centred both ways (JPEG, MPEG-1)
  chroma_siting_chart-yuv420p10-topleft.mkv   4:2:0, co-sited both ways (BT.2020 UHD, DV PAL)
  chroma_siting_chart-yuv420p10-untagged.mkv  4:2:0, left, with no chroma location
  chroma_siting_chart-yuv422p10-left.mkv      4:2:2, co-sited (BT.709, professional formats)
  chroma_siting_chart-yuv422p10-center.mkv    4:2:2, centred
  chroma_siting_chart-yuv422p10-untagged.mkv  4:2:2, co-sited, with no chroma location

JPEG has no siting field: every decoder assumes centred chroma (FFmpeg's mjpeg decoder labels the frames
center). So the JPEG sources are full range BT.601, 8-bit, with centred chroma, encoded with FFmpeg's mjpeg
encoder at its best quality and with flat quantization matrices (still baseline JPEG, but nearly lossless):

  chroma_siting_chart-yuvj420p-center.jpg / .mov   4:2:0, centred, as a JPEG still and as MJPEG in MOV
  chroma_siting_chart-yuvj422p-center.jpg / .mov   4:2:2, centred

Each gets a .yml for the test framework naming chroma_siting_chart.png as its reference and the siting the
chroma really has. Needs ffmpeg on the PATH (any version from 6.0).

    python sourceimages/make_chroma_siting_sources.py
"""
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from make_chroma_siting_chart import H, W, chart

HERE = Path(__file__).resolve().parent
KR, KB = 0.2126, 0.0722
# Chroma offsets in luma samples from the even sample, for each siting.
OFFSETS = {"left": (0, 0.5), "center": (0.5, 0.5), "topleft": (0, 0)}
# (name, subsampling, the siting the chroma has, the tag written)
FILES = [
    ("yuv420p10-left", (2, 2), "left", "left"),
    ("yuv420p10-center", (2, 2), "center", "center"),
    ("yuv420p10-topleft", (2, 2), "topleft", "topleft"),
    ("yuv420p10-untagged", (2, 2), "left", None),
    ("yuv422p10-left", (2, 1), "left", "left"),
    ("yuv422p10-center", (2, 1), "center", "center"),
    ("yuv422p10-untagged", (2, 1), "left", None),
]
# Flat quantization matrices (8 is the encoder's minimum), so the JPEG is still baseline but nearly lossless: with
# the standard chroma matrix, even at -qscale:v 1, the fine chroma detail moves the measured siting by 0.15 pixels.
FLAT = ",".join(["8"] * 64)
# (name, subsampling, suffix) of the JPEG sources, all centred.
JPEG_FILES = [
    ("yuvj420p-center", (2, 2), ".jpg"),
    ("yuvj420p-center", (2, 2), ".mov"),
    ("yuvj422p-center", (2, 1), ".jpg"),
    ("yuvj422p-center", (2, 1), ".mov"),
]
YML = """images: false
path: {path}
# {description}; made by make_chroma_siting_sources.py
reference: chroma_siting_chart.png
chroma_siting: {siting}
width: {w}
height: {h}
in: 0
duration: 1
rate: 25.0
"""


def blur(a, sigma, axis):
    """Gaussian blur along one axis, edges extended."""
    r = int(3 * sigma + 1)
    x = np.arange(-r, r + 1)
    k = np.exp(-x * x / (2 * sigma * sigma))
    k /= k.sum()
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    a = np.pad(a, pad, mode="edge")
    n = a.shape[axis] - 2 * r
    return sum(w * np.take(a, np.arange(i, i + n), axis) for i, w in enumerate(k))


def sample(plane, positions, axis):
    """plane at fractional positions along axis, by linear interpolation."""
    i0 = np.clip(np.floor(positions).astype(int), 0, plane.shape[axis] - 2)
    w = (positions - i0).reshape([-1 if a == axis else 1 for a in range(2)])
    return np.take(plane, i0, axis) * (1 - w) + np.take(plane, i0 + 1, axis) * w


def planes(rgb, sxsy, offsets, jpeg=False):
    """Y'CbCr planes: BT.709 limited range 10-bit, or (jpeg) BT.601 full range 8-bit."""
    kr, kb = (0.299, 0.114) if jpeg else (KR, KB)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = kr * r + (1 - kr - kb) * g + kb * b
    out = [np.round(y * 255) if jpeg else np.round(y * 876 + 64)]
    for c in ((b - y) / (2 * (1 - kb)), (r - y) / (2 * (1 - kr))):
        c = c * 255 + 128 if jpeg else c * 896 + 512
        for axis, step, offset in ((1, sxsy[0], offsets[0]), (0, sxsy[1], offsets[1])):
            if step > 1:
                c = sample(blur(c, 0.8, axis), step * np.arange(c.shape[axis] // step) + offset, axis)
        out.append(np.round(c))
    if jpeg:
        return [np.clip(p, 0, 255).astype("u1") for p in out]
    return [np.clip(p, 0, 1023).astype("<u2") for p in out]


def main():
    rgb = chart()
    tags = "-color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709".split()
    with tempfile.TemporaryDirectory() as tmp:
        for name, sxsy, siting, tag in FILES:
            pix_fmt = name.split("-")[0] + "le"
            raw = Path(tmp, name + ".yuv")
            raw.write_bytes(b"".join(p.tobytes() for p in planes(rgb, sxsy, OFFSETS[siting])))
            loc = ["-chroma_sample_location", tag] if tag else []
            out = HERE / f"chroma_siting_chart-{name}.mkv"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix_fmt, "-s", f"{W}x{H}",
                            *tags, *loc, "-i", str(raw), "-c:v", "ffv1", "-level", "3", *tags, *loc, str(out)],
                           check=True)
            fmt = "4:2:0" if sxsy[1] > 1 else "4:2:2"
            tagged = f"tagged {tag}" if tag else "no chroma location tag"
            description = (f"Lossless FFV1, BT.709 limited range {fmt} 10-bit, subsampled in numpy with {siting} "
                           f"chroma\n# ({tagged})")
            out.with_suffix(".mkv.yml").write_text(YML.format(path=out.name, description=description,
                                                               siting=siting, w=W, h=H))
            print(out.name)
        jpeg_tags = "-color_range pc -colorspace bt470bg -color_primaries bt709 -color_trc iec61966-2-1".split()
        for name, sxsy, suffix in JPEG_FILES:
            raw = Path(tmp, name + ".yuv")
            raw.write_bytes(b"".join(p.tobytes() for p in planes(rgb, sxsy, OFFSETS["center"], jpeg=True)))
            out = HERE / f"chroma_siting_chart-{name}{suffix}"
            single = ["-frames:v", "1", "-update", "1"] if suffix == ".jpg" else []
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", name.split("-")[0],
                            "-s", f"{W}x{H}", *jpeg_tags, "-i", str(raw), "-c:v", "mjpeg", "-qscale:v", "1",
                            "-qmin", "1", "-intra_matrix", FLAT, "-chroma_intra_matrix", FLAT, *jpeg_tags, *single,
                            str(out)], check=True)
            fmt = "4:2:0" if sxsy[1] > 1 else "4:2:2"
            description = (f"MJPEG (best quality), full range BT.601 {fmt} 8-bit, subsampled in numpy with centred "
                           "chroma\n# (JPEG has no siting field)")
            Path(f"{out}.yml").write_text(YML.format(path=out.name, description=description, siting="center",
                                                     w=W, h=H))
            print(out.name)


if __name__ == "__main__":
    main()
