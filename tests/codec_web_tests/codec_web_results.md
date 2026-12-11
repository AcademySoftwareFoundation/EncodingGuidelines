---
layout: default
nav_order: 6.51
title: Web Browser Codec Results
description: "Which H.264, HEVC, VP9 and AV1 formats play correctly in Chrome, Edge, Firefox and Safari on Windows, macOS, Linux and iOS."
parent: Test Output
---

Results submitted from the [Web Browser Codec Test Page](codec_web_test.html), in the same groups as its tests:
a table for each bit depth, with the rows grouped by 4:2:0, 4:2:2 and 4:4:4, then RGB. Each cell shows the result
on 🪟 Windows, 🍎 macOS, 🐧 Linux and 📱 iOS (iPad), and leaves out an OS that was not tested.

* ✅ plays with the right colors
* ⚠️ plays with wrong colors or reduced chroma
* ❌ not supported, decode error or no frame

<!-- results-table:start -->

### 8-bit Y'CbCr

| Layout | Codec | Chrome | Edge | Firefox | Safari |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 4:2:0 | H.264 | 🪟✅ 🍎✅ 🐧⚠️ 📱⚠️ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎⚠️ 📱⚠️ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱⚠️ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎⚠️ 📱⚠️ |
| | VP9 | 🪟✅ 🍎✅ 🐧⚠️ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎⚠️ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧⚠️ 📱⚠️ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱⚠️ |
| 4:2:2 | H.264 | 🪟✅ 🍎✅ 🐧✅ 📱✅ | 🪟✅ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 4:4:4 | H.264 | 🪟✅ 🍎✅ 🐧✅ 📱✅ | 🪟✅ 🍎✅ | 🪟❌ 🍎❌ 🐧✅ | 🍎✅ 📱✅ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟❌ 🍎⚠️ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |

### 10-bit Y'CbCr

| Layout | Codec | Chrome | Edge | Firefox | Safari |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 4:2:0 | H.264 | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟✅ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧❌ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎✅ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱✅ |
| 4:2:2 | H.264 | 🪟✅ 🍎✅ 🐧✅ 📱✅ | 🪟✅ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 4:4:4 | H.264 | 🪟✅ 🍎✅ 🐧✅ 📱✅ | 🪟✅ 🍎✅ | 🪟❌ 🍎❌ 🐧✅ | 🍎✅ 📱✅ |
| | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟✅ 🍎⚠️ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |

### 12-bit Y'CbCr

| Layout | Codec | Chrome | Edge | Firefox | Safari |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 4:2:0 | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 4:2:2 | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟❌ 🍎✅ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 4:4:4 | HEVC | 🪟✅ 🍎✅ 🐧❌ 📱✅ | 🪟❌ 🍎✅ | 🪟❌ 🍎⚠️ 🐧✅ | 🍎✅ 📱✅ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |

### RGB

| Depth | Codec | Chrome | Edge | Firefox | Safari |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 8-bit | H.264 | 🪟✅ 🍎✅ 🐧✅ 📱⚠️ | 🪟✅ 🍎✅ | 🪟❌ 🍎❌ 🐧✅ | 🍎⚠️ 📱⚠️ |
| | HEVC | 🪟⚠️ 🍎✅ 🐧❌ 📱⚠️ | 🪟❌ 🍎✅ | 🪟❌ 🍎⚠️ 🐧✅ | 🍎⚠️ 📱⚠️ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 10-bit | HEVC | 🪟⚠️ 🍎✅ 🐧❌ 📱⚠️ | 🪟❌ 🍎✅ | 🪟⚠️ 🍎⚠️ 🐧✅ | 🍎⚠️ 📱⚠️ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟✅ 🍎✅ 🐧✅ | 🍎❌ 📱❌ |
| 12-bit | HEVC | 🪟⚠️ 🍎✅ 🐧❌ 📱⚠️ | 🪟❌ 🍎✅ | 🪟❌ 🍎⚠️ 🐧❌ | 🍎⚠️ 📱⚠️ |
| | VP9 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟❌ 🍎❌ 🐧❌ | 🍎❌ 📱❌ |
| | AV1 | 🪟✅ 🍎✅ 🐧✅ 📱❌ | 🪟✅ 🍎✅ | 🪟⚠️ 🍎⚠️ 🐧⚠️ | 🍎❌ 📱❌ |

<!-- results-table:end -->

Notes:

* Each browser and OS is one machine's latest run, so a cell shows what that machine did, not everything a browser
  can do. Firefox on Linux is the run with FFmpeg installed; without it H.264 and HEVC are not supported.
* Windows: Chrome and Edge ran on a PC with an NVIDIA RTX 5070 Ti, and Firefox on a different PC with an NVIDIA
  GTX 980. Chrome and Edge gave the same results with and without the Microsoft HEVC Video Extensions. They decode
  HEVC on the GPU: with GPU acceleration disabled in Edge, none of the 12 HEVC movies played (that run is in the CSV
  but not the table), while H.264, VP9 and AV1 still did.
* On iOS, Chrome uses Apple's WebKit, like Safari, and the two gave the same results on the same iPad: no VP9 at all,
  and AV1 4:2:0 at 8 and 10-bit only. The page reports Chrome on iOS as an unknown browser; the script counts it as
  Chrome.
* Most results come from a copy of the video frame on a canvas, which can differ from what is on screen (Chrome and
  Firefox copies have a BT.601 blue error the screen does not). Check a ⚠️ by eye before relying on it.
* The table is made by [`make_results_table.py`](make_results_table.py) from a CSV export of the Results tab
  ([`browser_results.csv`](browser_results.csv), page version 2026-11-28l).
