#!/usr/bin/env python3
"""Summarize the codec web test results as a Markdown table.

Reads a CSV export of the "Results" tab of the collector Google Sheet (File > Download > CSV; see
google_sheet_collector.gs) and writes the tables in the layout of the test page: one table per bit depth for
Y'CbCr, with rows grouped by 4:2:0, 4:2:2 and 4:4:4, then one for RGB. The columns are browsers, and each cell shows
the result on each OS that has data: Windows, macOS, Linux and iOS.

Submissions listed in EXCLUDED are left out. Where an OS has several submissions for a browser, the one that appears last in the sheet is used (the sheet is
appended to in the order the results arrive).

Usage:
    make_results_table.py browser_results.csv                     # print the table
    make_results_table.py browser_results.csv --update codec_web_test.md
        # replace the text between the results-table markers in the page
"""

import argparse
import csv
import re
import sys
from collections import OrderedDict
from pathlib import Path

BROWSERS = ["Chrome", "Edge", "Firefox", "Safari"]
OSES = [("Windows", "🪟"), ("macOS", "🍎"), ("Linux", "🐧"), ("iOS", "📱")]
CODECS = ["H.264", "HEVC", "VP9", "AV1"]
LAYOUTS = ["4:2:0", "4:2:2", "4:4:4", "RGB"]

# Google Sheets turns "4:2:0" into a time of day, so the CSV can hold either form.
LAYOUT_NAMES = {
    "04:02:00": "4:2:0", "4:02:00": "4:2:0", "4:2:0": "4:2:0",
    "04:02:02": "4:2:2", "4:02:02": "4:2:2", "4:2:2": "4:2:2",
    "04:04:04": "4:4:4", "4:04:04": "4:4:4", "4:4:4": "4:4:4",
    "RGB": "RGB",
}

STATUS_ICONS = {
    "OK": "✅",
    "Wrong colors": "⚠️",
    "Reduced chroma": "⚠️",
    "Not supported": "❌",
    "Decode error": "❌",
    "No frame": "❌",
}

# Submissions left out of the tables because the browser was not in its normal configuration. They stay in the CSV.
EXCLUDED = {
    "8467c781": "Edge on Windows with the browser's GPU acceleration disabled",
}

# Submissions whose browser the page did not recognise. Chrome on iOS (CriOS in the user agent) is logged as Unknown.
BROWSER_OVERRIDES = {
    "eec49df7": "Chrome",
}

START = "<!-- results-table:start -->"
END = "<!-- results-table:end -->"


def load(path):
    """Return {(browser, os): {(codec, depth, layout): status}} using each OS's last submission."""
    latest = OrderedDict()   # (browser, os) -> submission id of the last submission seen
    cells = {}               # (browser, os, submission id) -> {movie: status}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            layout = LAYOUT_NAMES.get(row["Layout"].strip())
            if layout is None or row["Status"] not in STATUS_ICONS:
                print(f"skipping row: layout {row['Layout']!r}, status {row['Status']!r}", file=sys.stderr)
                continue
            sid = row["Submission ID"]
            key = (BROWSER_OVERRIDES.get(sid, row["Browser"]), row["OS"])
            if sid in EXCLUDED:
                continue
            latest[key] = sid
            movie = (row["Codec"], int(row["Bit depth"]), layout)
            cells.setdefault((*key, sid), {})[movie] = row["Status"]
    return {key: cells[(*key, sid)] for key, sid in latest.items()}, latest


def cells_for(results, movie):
    """The browser columns of one row: each OS with data for this movie, as an OS icon and a status icon."""
    cells = []
    for browser in BROWSERS:
        parts = [f"{icon}{STATUS_ICONS[results[(browser, os_name)][movie]]}"
                 for os_name, icon in OSES
                 if (browser, os_name) in results and movie in results[(browser, os_name)]]
        cells.append(" ".join(parts) if parts else "–")
    return cells


def table(results, movies, group_header, group_of):
    """One table. Rows are in group order; the group's name is shown on its first row only."""
    lines = [f"| {group_header} | Codec | " + " | ".join(BROWSERS) + " |",
             "| :--- | :--- | " + " | ".join(":---" for _ in BROWSERS) + " |"]
    previous = None
    for movie in movies:
        group = group_of(movie)
        label = group if group != previous else ""
        previous = group
        lines.append(f"| {label} | {movie[0]} | ".replace("|  |", "| |", 1) + " | ".join(cells_for(results, movie)) + " |")
    return "\n".join(lines)


def build_tables(results):
    """Same layout as the test page: one table per bit depth for Y'CbCr (grouped by 4:2:0, 4:2:2, 4:4:4), then RGB."""
    found = {m for r in results.values() for m in r}

    def order(m):
        return (m[1], LAYOUTS.index(m[2]), CODECS.index(m[0]))

    sections = []
    for depth in sorted({m[1] for m in found if m[2] != "RGB"}):
        movies = sorted((m for m in found if m[1] == depth and m[2] != "RGB"), key=order)
        sections.append(f"### {depth}-bit Y'CbCr\n\n" + table(results, movies, "Layout", lambda m: m[2]))
    rgb = sorted((m for m in found if m[2] == "RGB"), key=order)
    if rgb:
        sections.append("### RGB\n\n" + table(results, rgb, "Depth", lambda m: f"{m[1]}-bit"))
    return "\n\n".join(sections)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--update", metavar="PAGE.md", help="replace the text between the results-table markers")
    args = ap.parse_args()

    results, latest = load(args.csv)
    table = build_tables(results)
    if not args.update:
        print(table)
        return

    page = Path(args.update)
    text = page.read_text()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        sys.exit(f"{page} has no {START} ... {END} markers")
    page.write_text(pattern.sub(lambda _: f"{START}\n\n{table}\n\n{END}", text))
    print(f"updated {page}: {len(results)} browser/OS combinations", file=sys.stderr)


if __name__ == "__main__":
    main()
