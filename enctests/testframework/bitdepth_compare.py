"""
How many bits of precision an encode really kept, whatever its pix_fmt says. ProRes 4444 always decodes as
12-bit, for example, but prores_ks only takes 10-bit input.

The source (sourceimages/bitdepth_steps.py) is 64 grey patches whose limited-range Y' values are one 12-bit
code apart. 10-bit precision can only tell about 16 of them apart, and 8-bit about 4. Each patch is read as
its median pixel, not its mean, so dithering does not count as precision.
"""
import numpy as np

from . import ycbcr_compare

GRID = 8              # GRID x GRID patches
FIRST_CODE = 2000     # 12-bit Y' of the first patch
PATCHES = GRID * GRID


def patch_levels(plane, bits):
    """The median of the middle of each patch, in 12-bit code values."""
    height, width = plane.shape
    ph, pw = height // GRID, width // GRID
    levels = []
    for row in range(GRID):
        for col in range(GRID):
            middle = plane[row * ph + ph // 4:(row + 1) * ph - ph // 4, col * pw + pw // 4:(col + 1) * pw - pw // 4]
            values = np.sort(middle, axis=None)
            levels.append(float(values[(values.size - 1) // 2]) * 2.0 ** (12 - bits))
    return levels


def compare(movie, ffmpeg, ffprobe):
    info = ycbcr_compare.probe(ffprobe, movie)
    if not info or "pix_fmt" not in info:
        return {"success": False, "testresult": "Unable to read movie"}
    planes, _, bits, _, _ = ycbcr_compare.decode_planes(ffmpeg, movie, info["pix_fmt"], int(info["width"]),
                                                         int(info["height"]))
    distinct = len(set(patch_levels(np.asarray(planes[0]), bits)))
    # Capped at 12: the patches cannot show more.
    effective = min(12.0, 12 - np.log2(PATCHES / distinct))
    return {"success": True, "testresult": "ok", "pix_fmt": info["pix_fmt"], "bits": bits,
            "distinct_levels": distinct, "effective_bits": round(float(effective), 1)}
