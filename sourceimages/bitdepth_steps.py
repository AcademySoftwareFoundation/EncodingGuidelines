#!/usr/bin/env python3
"""Write bitdepth-steps-16bit.png, the source for the bitdepth comparison (testframework/bitdepth_compare.py)."""
import subprocess
from pathlib import Path

import numpy as np

WIDTH, HEIGHT, GRID, FIRST_CODE = 1920, 1080, 8, 2000

# Full-range 16-bit greys that convert to limited-range 12-bit Y' FIRST_CODE, FIRST_CODE + 1, ...
codes = FIRST_CODE + np.arange(GRID * GRID).reshape(GRID, GRID)
greys = np.round((codes - 256) / 3504 * 65535).astype("<u2")
image = np.repeat(np.repeat(greys, HEIGHT // GRID, 0), WIDTH // GRID, 1)
rgb = np.repeat(image[:, :, None], 3, 2)

subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{WIDTH}x{HEIGHT}",
                "-i", "-", "-frames:v", "1", str(Path(__file__).with_name("bitdepth-steps-16bit.png"))],
               input=rgb.tobytes(), check=True)
