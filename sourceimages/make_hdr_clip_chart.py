"""
Write hdr_clip_chart.png: the "where does the picture clip?" chart of tests/hdr_metadata_simple.py (test 1,
"Mastering peak"), without the per-file label, as a source for enctests/test_configs/hdr_metadata_tests.yml.

The chart is a row of grey steps from 203 to 5000 cd/m2 (PQ), each with an inner square about 14% brighter.
Encoded twice with the same pixels, once with a 1000 cd/m2 mastering peak and once with 4000, it shows whether an
application reads the metadata: one that does clips the 1000 version at 1000 (the inner squares vanish above
it) and compresses the 4000 version to make room, so the clip point moves right. One that ignores the metadata
shows the two the same.

16-bit R'G'B' PNG in PQ with BT.2020 primaries, tagged so (cICP), 1920x1080. Needs Pillow and an ffmpeg that
writes cICP (6.1 or later):
    python sourceimages/make_hdr_clip_chart.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))
from hdr_metadata_display_chart import DIM, Canvas, write_png  # noqa: E402
from hdr_metadata_simple import CLIP_STEPS, steps_row  # noqa: E402


def chart():
    c = Canvas()
    c.text(40, 24, "Where does the picture clip?", 46)
    c.text(40, 86, "The last step whose inner square you can still see is where this file clips.", 28)
    c.text(40, 134, "The metadata is in the file name: md1000 = 1000 cd/m2 mastering peak, md4000 = 4000.", 26,
           colour=DIM)
    steps_row(c, CLIP_STEPS, 300, 320, False)
    c.text(40, 820, "Steps in cd/m2 (PQ). The inner square is about 14% brighter than its step.", 26, colour=DIM)
    c.text(40, 860, "Compare the md1000 and md4000 files: if the clip point moves, the application reads the "
                    "metadata.", 26, colour=DIM)
    return c.signal()


if __name__ == "__main__":
    out = HERE / "hdr_clip_chart.png"
    with tempfile.TemporaryDirectory() as tmp:
        write_png(chart(), out, tmp)
    print("Wrote", out)
