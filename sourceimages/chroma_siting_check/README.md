---
layout: default
nav_order: 1
title: Chroma Siting Check
parent: Chroma Siting Tests
grand_parent: Test Output
---

# Chroma Siting Check: Does the Player Follow the Label?

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

**[Open the viewer page](view.html)** to go through the files in a browser. For a desktop player (OpenRV, xStudio,
RV, mpv, QuickTime Player), use the [desktop copies](#desktop-players).

Each file is made for its own chroma siting label. A player that follows the label shows a flat field; any other
player shows the word **WRONG**. So the rule is the same for every file: blank is right.

The [viewer page](view.html) shows each file at exactly one video pixel per screen pixel, records your answers, and
gives a summary to copy. Next to each file it shows two small simulated pictures, made from the chart before
encoding and blurred as if seen from across the room: what a player that follows the label shows, and what one
that uses the other siting in every direction shows (`-right.png` and `-wrong.png` next to each file, half size;
`make_chroma_siting_check.py --previews` writes only these). It leaves out the ProRes files in browsers other than
Safari, which cannot play them. In other players, open the files at 100%. For what a wrong player is doing instead (which
filter, not just which position), use the [4:2:2 player chart](../../ChromaSitingPlayerChart.html); to see single
pixels, the [pixel charts](../../ChromaSitingPixelChart.html).

## The display link check

Before the videos, the viewer page shows a still picture,
[chroma_siting_check_link.png](chroma_siting_check_link.png), that checks the path from the browser to the screen.
Some graphics cards send YCbCr 4:2:2 or 4:2:0 instead of RGB, most often over HDMI, which halves the colour detail on
the way to the panel. That puts a siting of its own on top of the browser's, and can make a right result show
**WRONG** or hide a wrong one, depending on which siting the link uses. So the page does not take answers for the
videos until the link check passes on the screen the window is on, and asks again if the window moves to another
screen or the scale changes.

The word is a one-pixel checkerboard of two colours, and the background a checkerboard of 4x4 blocks of the same
two. Both contain the same pixels, so over an RGB link the word is the same colour as the background from a
distance, whatever the display's gamma. Subsampling mixes the colours of neighbouring pixels: inside the word every neighbour is the other colour, in
the blocks most are the same, so the word changes colour and shows. Simulated for 4:2:2 and 4:2:0 with the chroma
dropped, filtered co-sited, or averaged in pairs, at either pixel phase, the word's contrast is at least 0.039 in
Oklab, against 0.0002 over RGB. That is as large as what such a link does to the check files themselves (0.03 to
0.06), so a blank link check means the link is not the cause.

**Judge the colour, not the texture.** The word always shows as a finer checkerboard than the background, even from
across a room on a screen with large pixels (a 27" 2560x1440, say), because the two colours differ in brightness.
That cannot be designed away: the link's error comes from the two colours' different luma, and pairs of nearly
equal brightness, which hide the texture, were simulated at a worst case of only 0.011 to 0.025. So the page asks
whether the letters are a *different colour* from the background, and lighter or darker counts, as in the simulated
"Wrong" picture. Squinting, or looking slightly out of focus, hides the texture and leaves the colour. If the colour
differs, set the graphics card's output colour format to RGB and the range to Full, or connect with DisplayPort.

## The baseline

The second file on the viewer page is
[420-h264-untagged.mp4](chroma_siting_check_420-h264-untagged.mp4): untagged 8-bit H.264, the most common video
there is, which every browser tested so far gets right in its normal drawing path. If it shows **WRONG**, the
browser is drawing video through a path that does not even get the default right, and the other files then
describe that path rather than the browser's normal behaviour. On one Windows machine, plugging in a second screen
on another graphics chip did it (see [Windows](#windows)).

Unlike the link check, the baseline does not stop the page: those results are real, and are what anyone with the
same setup sees. The page shows a warning on every file instead, and each submission records whether the baseline
passed, so the two kinds of result can be told apart. Answers are kept separately for each screen, and the summary
says which screen, and whether the desktop spans more than one (Chromium only).

## The files

A 4:2:0 file has two panels, Across and Down, which can be wrong independently; a 4:2:2 file has only Across. The
HEVC files are 10-bit and the H.264 files 8-bit, so that browsers play them. The FFV1 (`.mkv`) and MXF files are
for desktop players.

| File | Label | Should be |
| :--- | :--- | :--- |
| [420-hevc-untagged.mp4](chroma_siting_check_420-hevc-untagged.mp4), [420-h264-untagged.mp4](chroma_siting_check_420-h264-untagged.mp4) | None | Across co-sited, Down centered (`left`, the default) |
| [420-hevc-left.mp4](chroma_siting_check_420-hevc-left.mp4), [420-lossless-left.mkv](chroma_siting_check_420-lossless-left.mkv) | `left` | Across co-sited, Down centered |
| [420-hevc-topleft.mp4](chroma_siting_check_420-hevc-topleft.mp4), [420-h264-topleft.mp4](chroma_siting_check_420-h264-topleft.mp4), [420-lossless-topleft.mkv](chroma_siting_check_420-lossless-topleft.mkv) | `topleft` | Co-sited both ways |
| [420-hevc-center.mp4](chroma_siting_check_420-hevc-center.mp4), [420-h264-center.mp4](chroma_siting_check_420-h264-center.mp4), [420-lossless-center.mkv](chroma_siting_check_420-lossless-center.mkv) | `center` | Centered both ways |
| [420-av1-untagged.mp4](chroma_siting_check_420-av1-untagged.mp4), [420-vp9-untagged.webm](chroma_siting_check_420-vp9-untagged.webm) | None (AV1 `chroma_sample_position` 0, unknown) | Across co-sited, Down centered |
| [420-av1-left.mp4](chroma_siting_check_420-av1-left.mp4), [420-vp9-left.webm](chroma_siting_check_420-vp9-left.webm), [420-vp9-mp4-left.mp4](chroma_siting_check_420-vp9-mp4-left.mp4) | `left` (AV1 1, MP4 `vpcC` 0) | Across co-sited, Down centered |
| [420-av1-topleft.mp4](chroma_siting_check_420-av1-topleft.mp4), [420-vp9-topleft.webm](chroma_siting_check_420-vp9-topleft.webm), [420-vp9-mp4-topleft.mp4](chroma_siting_check_420-vp9-mp4-topleft.mp4) | `topleft` (AV1 2, MP4 `vpcC` 1) | Co-sited both ways |
| [420-vp9-mp4-untagged.mp4](chroma_siting_check_420-vp9-mp4-untagged.mp4) | Not set, so FFmpeg writes `vpcC` 1 (`topleft`) | Across co-sited, Down centered: the label is wrong |
| [422-prores-untagged.mov](chroma_siting_check_422-prores-untagged.mov), [422-hevc-untagged.mp4](chroma_siting_check_422-hevc-untagged.mp4), [422-dnxhr-untagged.mxf](chroma_siting_check_422-dnxhr-untagged.mxf) | None (MXF `ColorSiting` 0) | Co-sited |
| [422-lossless-left.mkv](chroma_siting_check_422-lossless-left.mkv) | `left` | Co-sited |
| [422-lossless-center.mkv](chroma_siting_check_422-lossless-center.mkv), [422-dnxhr-center.mxf](chroma_siting_check_422-dnxhr-center.mxf) | `center` (MXF `ColorSiting` 1) | Centered |
| [420-jpeg-center.jpg](chroma_siting_check_420-jpeg-center.jpg), [420-mjpeg-center.mov](chroma_siting_check_420-mjpeg-center.mov) | None: JPEG has no field, and is always centered | Centered both ways |
| [422-jpeg-center.jpg](chroma_siting_check_422-jpeg-center.jpg), [422-mjpeg-center.mov](chroma_siting_check_422-mjpeg-center.mov) | None: JPEG has no field, and is always centered | Centered |

The AV1 (`libsvtav1`) files are 10-bit and the VP9 (`libvpx-vp9`, lossless) files 8-bit. AV1 can say `left` or
`topleft` in the bitstream but has no value for centered, so there is no AV1 `center` file. VP9 has no siting field in
the bitstream: WebM carries it in the `Colour` element, MP4 in the `vpcC` box, which has only two values, vertical
(`left`) and co-located (`topleft`). FFmpeg writes anything but `left` as co-located, so a VP9 MP4 made without a
chroma location, as most are, says `topleft` while its chroma is `left`: `420-vp9-mp4-untagged.mp4` shows **WRONG**
down in a player that reads the box, and that is the file's fault, not the player's. FFmpeg reads neither the
`vpcC` box nor MXF's `ColorSiting`, so it decodes `420-vp9-mp4-topleft.mp4` as `left`.

[422-dnxhr-center.mxf](chroma_siting_check_422-dnxhr-center.mxf) is an edge case, not something you are likely
to meet: DNxHR is co-sited in practice, and nothing we know of writes centered 4:2:2 into MXF (FFmpeg cannot; the
file's `ColorSiting` was patched in afterwards). It checks whether a player reads the MXF label at all. FFmpeg
does not, so neither do players built on it, and they show **WRONG**. That says nothing about how they handle real
DNxHR files; judge those with [422-dnxhr-untagged.mxf](chroma_siting_check_422-dnxhr-untagged.mxf).

The JPEG files are full range BT.601 and 8-bit, as JPEG is. They check that a player keeps JPEG's centered chroma
(an image viewer or browser for the `.jpg`, a video player for the MJPEG `.mov`). They are not on the viewer page
yet; open them at 100%.

Every name starts with `chroma_siting_check_`. The files are 640 pixels wide and 360 high (216 for 4:2:2), and the
whole set is under 2 MB. They are made by [make_chroma_siting_check.py](../make_chroma_siting_check.py), and
[tests/chroma_siting_check.py](../../tests/chroma_siting_check.py) measures them as FFmpeg decodes them, or from a
1:1 screenshot (`--capture`). Do not re-encode them: compression blurs the one-pixel stripes.

### HDR10 {#hdr10}

HDR video often takes a different path through a player (tone mapping, macOS EDR, a TV's HDR mode), and HDR10 is
where the specifications disagree most (see [What specifications ask for](../../ChromaSiting.html#what-specifications-ask-for)).
These are HEVC Main 10, BT.2020, PQ, with mastering display and content light level metadata; only the chroma
location in the VUI differs:

| File | VUI chroma location | Should be |
| :--- | :--- | :--- |
| [420-hevc-pq-untagged.mp4](chroma_siting_check_420-hevc-pq-untagged.mp4) | None (so `left`) | Across co-sited, Down centered |
| [420-hevc-pq-left.mp4](chroma_siting_check_420-hevc-pq-left.mp4) | 0 (`left`), written explicitly | Across co-sited, Down centered |
| [420-hevc-pq-topleft.mp4](chroma_siting_check_420-hevc-pq-topleft.mp4) | 2 (`topleft`), as Ultra HD Blu-ray, ATSC 3.0 and DVB BT.2020 use | Co-sited both ways |

Every pixel is between 1 and 100 cd/m<sup>2</sup> (MaxCLL 100) and inside the BT.709 gamut, so no display tone maps
or gamut maps it, and a screenshot does not clip it.

### Rotated copies

Phone video is often stored sideways with a display matrix that turns it upright. The label describes the stored
frame, so a player has to rebuild the chroma on the stored frame's grid and then rotate, or swap the siting if it
rotates the Y'CbCr planes first. These copies are stored turned 90 degrees and say to turn them back:

* [420-hevc-left-rot90.mp4](chroma_siting_check_420-hevc-left-rot90.mp4)
* [420-hevc-topleft-rot90.mp4](chroma_siting_check_420-hevc-topleft-rot90.mp4)
* [420-h264-untagged-rot90.mp4](chroma_siting_check_420-h264-untagged-rot90.mp4)
* [420-h264-topleft-rot90.mp4](chroma_siting_check_420-h264-topleft-rot90.mp4)
* [422-hevc-untagged-rot90.mp4](chroma_siting_check_422-hevc-untagged-rot90.mp4)
* [422-prores-untagged-rot90.mov](chroma_siting_check_422-prores-untagged-rot90.mov)

Their Across panel on screen tests the stored frame's vertical siting, so a rotated 4:2:2 file has a Down panel
instead. Each should be blank, as for the file it was made from.

## Viewing them

* **Check the display link first, then the baseline**, on each screen you use (see
  [above](#the-display-link-check)). A computer with two screens on two graphics chips (a processor's built-in one
  and a discrete card, say) can change the results on both screens, from the drawing path as well as the link: try
  with the second screen unplugged too, and say which in the note.
* **Exactly 100%, from a distance.** A viewer that scales the picture averages the code values first, and the word
  disappears whatever the player does. The scale check at the top right shows it: its two halves look equally
  bright from a distance only at 100%.
* **The display mode must be 1:1 with the panel.** A macOS "looks like" mode that is not the panel's native
  resolution or exactly half of it rescales everything, so every file looks right. The viewer page warns when the
  OS is sending a width no panel has (6400 for a 4K screen at "looks like 3200x1800").
* **Large pixels need more distance.** On a screen with about 110 pixels per inch, such as a 27" 2560x1440, the
  stripes and the word's outline are easy to see close up. Stand back further than for a Retina screen.
* **Browsers draw video in more than one way**: handed to the operating system, or composited into the page.
  Clicking, pausing, or showing controls can switch between them on some browsers. The viewer page has switches
  for the browser's own video controls and nearest-neighbor rendering (under "Advanced"), and a link to open the
  file on its own, to compare. A result that changes with these is a real difference between the browser's drawing
  paths, not a fault in the file. On Chrome 158 on Windows they changed nothing; a second screen did.
* **HDR10 needs an HDR display in its HDR mode**, with the whole window on it: on a Mac, a window on (or partly on)
  an SDR screen is tone mapped to SDR. On a TV, turn off dynamic tone mapping, sharpening and noise reduction, and
  use a mode with no picture processing (Filmmaker or Cinema mode).

## Desktop players {#desktop-players}

For a desktop player, use the copies in the `desktop` folder next to this page. They have the same charts, made the same way, with
the two simulated pictures from the viewer page added below each chart: what the chart looks like from a distance
when the player is right (blank) and when it is wrong (the word shows). The pictures are blurred, so the player's
own chroma siting barely changes them, and you can compare the chart with them in the player itself. The set has
every file in [the table above](#the-files) except the HDR10 and rotated ones, including the FFV1 (`.mkv`) and MXF
files that browsers cannot play. They are made by `make_chroma_siting_check.py --desktop`, and
`tests/chroma_siting_check.py` measures them as it does the others.

[desktop/chroma_siting_check.otio](desktop/chroma_siting_check.otio) lists them in order, one frame each, so in
OpenRV or xStudio you can open it and step through the files frame by frame. Its paths are relative to the
`.otio`, so keep it in the folder with the files.

1. **Check the display link** with [chroma_siting_check_link.png](chroma_siting_check_link.png), opened at 100% in
   the player, as on the viewer page: from a distance the word should be the same color as the background.
2. **View at exactly 100%** (one video pixel per screen pixel): set the player's zoom to 1:1 or actual size. A
   player that fits the picture to the window scales it, and every chart looks right. The scale check at the top
   right of each chart shows it.
3. **Start with the baseline**, `420-h264-untagged`, then go through the rest. For each panel, compare the chart
   with the two pictures below it, from across the room: blank like "Right", or a word like "Wrong".
4. **For a file that shows WRONG**, the [4:2:2 player chart](../../ChromaSitingPlayerChart.html) shows what the
   player does instead (which filter), and the [pixel charts](../../ChromaSitingPixelChart.html) show it pixel by
   pixel, for a bug report.

Expect `422-dnxhr-center.mxf` to show **WRONG** in any player built on FFmpeg: it only checks whether the player
reads the MXF label, and real DNxHR is co-sited (see [the note above](#the-files)).

OpenRV and xStudio do not display HDR, which is why the HDR10 files are left out. Rotated video is left out
because these players were not tested with display matrices.

## How it works

A panel's background repeats a four-pixel cycle of stripes, vertical for Across and horizontal for Down, and the
word has the same chroma with the luma of the mirror image. If the mirror passes through a chroma sample, any player
that treats the samples as co-sited, with any symmetric filter, rebuilds the word as the exact mirror image of the
background: the two contain the same pixels and the word disappears. A player that thinks the samples are centered
pairs luma and chroma differently in the two, and the word shows. Mirrored between two pixels instead, it is the
other way round. Each panel uses the mirror that matches the label.

So the right answer is exact whatever the filter, the display's gamma, or a view transform. The colors were chosen
so that a wrong player differs by at least 0.065 in Oklab (linear light), or 0.071 for HDR10, with every pixel in
gamut; [`chroma_siting_420_colours.py`](../chroma_siting_420_colours.py) checks them. Where the word's edge crosses
the stripes, the pattern changes phase, which would show as an outline, so the edge is staggered by 0 to 7 pixels
from row to row. Close up the word is still faintly visible as a change of texture: judge it from a distance.

## Results

### Players

These are what the players did with the full HD [4:2:0 chart](#the-full-hd-420-chart) and the
[4:2:2 player chart](../../ChromaSitingPlayerChart.html), restated as what the check files should show. They are
not yet measured with the check files themselves. Measured on macOS 26 (Apple M2) from window screenshots at 1:1.

4:2:0, SDR. **WRONG** across means the color is half a pixel to the right; down, half a line too high or too low:

| Player | HEVC `left` | HEVC `topleft` | HEVC `center` | H.264 untagged | H.264 `topleft` | H.264 `center` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Safari 26.6.2 | Blank | Blank | Blank | Blank | **WRONG** both | Blank |
| Chrome 156 | Blank | Blank | Blank | Blank | **WRONG** both | Blank |
| Firefox 152 | Blank | **WRONG** down | **WRONG** across | Blank | **WRONG** down | **WRONG** across |
| OpenRV 3.1.0 | **WRONG** across | **WRONG** both | Blank | **WRONG** across | **WRONG** both | Blank |
| xStudio, with the 4:2:2 fix | Blank | **WRONG** down | **WRONG** across | **WRONG** across | **WRONG** both | not tested |

The H.264 files are 8-bit. Chrome showed 10-bit H.264 centered across (it gets 8-bit right), and xStudio 8-bit HEVC
centered across: there it is the bit depth, not the codec, that matters.

HDR10 (macOS 26.6.2, built-in XDR display at its native 3024x1964, no other displays; OpenRV and xStudio do not
display HDR), and 4:2:2:

| Player | HDR10 untagged, `left` | HDR10 `topleft` | 4:2:2 HEVC | 4:2:2 ProRes |
| :--- | :--- | :--- | :--- | :--- |
| Safari 26.6.2 | Down **faint** | Blank | Blank | Nearly blank, stripes close up |
| Chrome 157 (4:2:2: 156) | Down **faint** | Blank | Blank | Does not play |
| Firefox 159 (4:2:2: 152) | Blank | **WRONG** down | Vertical chroma also lost | Does not play |
| QuickTime Player 10.5 | Down **faint** | Blank | not tested | not tested |
| OpenRV 3.1.0 | — | — | **WRONG** | **WRONG** |
| xStudio, with the 4:2:2 fix | — | — | Blank | Blank |

"Faint": Safari, Chrome and QuickTime Player place untagged and `left` HDR10 chroma between the two vertical
positions, or blur it vertically; on the chart both down bands kept a checkerboard at a quarter to a third of the
contrast of a wrong band. They follow a `topleft` tag exactly. The same SDR files were right, so the cause is
probably the macOS HDR video path the three share (not confirmed). Safari's ProRes takes each odd column's chroma
from the nearest sample, and rounding decides which, so it is close to right over an area but every odd pixel is
wrong. The rotated files have not been tried in any player on macOS yet.

Rechecked on the same Mac with [view_420_chart.html](view_420_chart.html), measuring window screenshots of Safari
and Chrome against the chart decoded each way (December 2026):

* Safari and Chrome gave the same measurements for every file, so both hand the video to the same macOS
  conversion. A screenshot shows that conversion, not what the display hardware does after it.
* The H.264 `topleft` files, 8-bit and 10-bit, came out centered both ways. They carry `chroma_sample_loc_type` 2,
  exactly as the HEVC `topleft` file does (checked with `-bsf:v trace_headers`), and that one comes out right, so
  macOS reads `topleft` from HEVC but not from H.264.
* HDR10 untagged and `left` gave identical results, with the down bands about a quarter as blocky as with the
  wrong siting; `topleft` came out exactly right. So macOS reads the HDR10 label, but does not place `left` chroma
  where it should.
* When Chrome draws the video itself, it ignores the label and centers the chroma both ways, for every file. This
  happens with a CSS filter on the video element (the viewer's "Draw in the browser's compositor" switch), on the
  built-in display and on an external one. Safari is unchanged with the filter.

### Windows

Chrome 158 on Windows 11 with an NVIDIA RTX 5070 Ti, measured with the check files themselves, by eye, on the viewer
page. The main screen is a Dell S2716DG (2560x1440, DisplayPort, 100% scale), on the NVIDIA card; the second, a
Lenovo M14 (1920x1080, USB-C), is on the processor's AMD graphics. The link check passed in every case, and
`chrome://gpu` showed the NVIDIA card active, and Windows the video decoded on it, in both setups.

| File | Dell alone | Dell, M14 also connected | M14 (Dell connected) |
| :--- | :--- | :--- | :--- |
| 4:2:0 untagged and `left` (H.264 and HEVC; the baseline) | Blank | **WRONG** both | **WRONG** both |
| 4:2:0 `topleft` | **WRONG** down | **WRONG** across | **WRONG** across |
| 4:2:0 `center` | **WRONG** across | **WRONG** down | **WRONG** down |
| 4:2:2 HEVC | **WRONG** | **WRONG** | **WRONG** |
| HDR10 untagged and `left` (on SDR screens) | **WRONG** across | **WRONG** across | **WRONG** across |
| HDR10 `topleft` (on SDR screens) | **WRONG** both | **WRONG** both | **WRONG** both |
| Rotated 90 (all six) | **WRONG** all | see below | see below |

Chrome followed none of the labels, unlike Chrome on macOS. Every 4:2:0 SDR file got one fixed placement, whatever
its label: with the Dell alone, co-sited across and centred down, which is the default, so untagged video looks
right; with the M14 connected, on either screen, centred across and co-sited down, so every ordinary video is half
a pixel and half a line out. 4:2:2 was centred across, and HDR10 (tone mapped to SDR here) centred both ways, in
both setups. The controls and nearest-neighbour switches changed nothing.

Chrome applies an NVIDIA driver workaround, `use_g22_topleft_color_space_for_yuv_vp`
([crbug.com/556956704](https://crbug.com/556956704)), that relabels `left`-sited YUV copies as top-left; it may
explain the co-sited vertical placement with two screens, when the video is copied rather than shown as an overlay,
but not the centred horizontal one. Not confirmed.

With the Dell alone, every rotated file showed **WRONG** on every panel (a first run, counting only differences in
hue as WRONG, was mixed; a word that is only lighter or darker counts too). A screen capture of
`420-hevc-left-rot90` showed it drawn pixel for pixel (the scale check exact), and its panels matched Chrome
rebuilding the chroma by sample repeat on the stored frame, not by interpolation: each chroma sample fills two
pixels across, and its own row and the one above it down (mean error 2.8 of 255 against 5.0 for the next best of
72 placements and filters tried). No label can come out blank that way. With the M14 connected the rotated files
matched the fixed placement above, applied before the rotation.

If you go through the files, please press **Submit results** on the [viewer page](view.html): it sends your answers,
the browser and display details to the project's results sheet. Or copy the summary into an issue on the repository.

### FFmpeg

Measured with `python tests/chroma_siting_check.py` on 9.1. 9.0.2 is the same, except that planar RGB treats every
file as centered both ways.

Untagged H.264 and HEVC come out right with no filter because their decoders report `left` when the stream says
nothing, but the AV1 and VP9 decoders report no location, and libswscale then assumes centered. So
`ffmpeg -i file.webm frame.png` puts untagged AV1 or VP9 4:2:0 chroma half a pixel to the right; use `zscale`
(measured on 9.1 with the AV1 and VP9 files).

| Conversion | Files not rotated | Rotated files |
| :--- | :--- | :--- |
| `zscale` | Blank, except **WRONG** for the MXF with `ColorSiting` 1 and, down, the VP9 MP4 labelled `topleft` (FFmpeg reads neither label) | **WRONG** |
| No filter, to planar RGB | Blank, except **WRONG** across where FFmpeg reads no label and so assumes centered: the untagged 4:2:2 files, untagged AV1 and VP9, and every VP9 MP4 | **WRONG** |
| No filter, to packed RGB | **WRONG** across for everything but `center`, and down too for 8-bit `topleft` | **WRONG** |

FFmpeg gets every rotated file wrong. Its autorotate inserts `transpose` on the Y'CbCr planes, and `transpose` does
not change the chroma location, so the conversion to RGB that follows puts the chroma in the wrong place, with
`zscale` as well as libswscale (measured on 9.0.2 and 9.1; `libavfilter/vf_transpose.c` is unchanged on the master
branch). Decoding with `-noautorotate`, converting with `zscale` and rotating the RGB gives a blank field. Any tool
built on FFmpeg that rotates the same way has the same problem.

## The full HD 4:2:0 chart

The player results above came from an earlier, full HD chart that uses the same mirror trick. Instead of one answer
per label it has four bands, and the bands that turn into flat fields say what the player assumes:

| Band | Flat when the player treats the chroma as | Right for |
| :--- | :--- | :--- |
| Across: co-sited | co-sited across | H.264, HEVC, AV1 and BT.2020 4:2:0 |
| Across: centered | centered across (also sample repeat) | JPEG, MPEG-1 |
| Down: centered ("left") | centered down | H.264, HEVC and AV1 by default (FFmpeg's `left`) |
| Down: co-sited ("topleft") | co-sited down | BT.2020, and files tagged `topleft` |

| `zscale`: across co-sited, down centered | libswscale on 9.0: centered both ways |
| :--- | :--- |
| ![The 4:2:0 chart from a distance, decoded with zscale](../../static/chroma-siting/player_chart_420_distance_zscale.png) | ![The 4:2:0 chart from a distance, decoded with libswscale](../../static/chroma-siting/player_chart_420_distance_libswscale.png) |

It is useful when a result is neither one thing nor the other, as with the HDR10 files above. To check it in a browser, open
[view_420_chart.html](view_420_chart.html): it shows each file at 1:1, asks which bands are flat, and says which
siting the browser assumed, with a simulated picture of each. The files are in
`sourceimages/`, made by [make_chroma_siting_player_chart_420.py](../make_chroma_siting_player_chart_420.py) and
measured by `tests/chroma_siting_player_chart.py --420`:

* SDR: [chroma_siting_player_chart_420-hevc.mp4](../chroma_siting_player_chart_420-hevc.mp4) (HEVC Main 10, `left`),
  [-h264.mp4](../chroma_siting_player_chart_420-h264.mp4) (8-bit, untagged),
  [-h264-10bit.mp4](../chroma_siting_player_chart_420-h264-10bit.mp4),
  [-hevc-8bit.mp4](../chroma_siting_player_chart_420-hevc-8bit.mp4), and copies tagged `topleft` and `center`
  ([-hevc-topleft.mp4](../chroma_siting_player_chart_420-hevc-topleft.mp4),
  [-hevc-center.mp4](../chroma_siting_player_chart_420-hevc-center.mp4),
  [-h264-topleft.mp4](../chroma_siting_player_chart_420-h264-topleft.mp4),
  [-h264-center.mp4](../chroma_siting_player_chart_420-h264-center.mp4),
  [-h264-10bit-topleft.mp4](../chroma_siting_player_chart_420-h264-10bit-topleft.mp4),
  [-h264-10bit-center.mp4](../chroma_siting_player_chart_420-h264-10bit-center.mp4)), with a lossless copy in
  [-lossless.mkv](../chroma_siting_player_chart_420-lossless.mkv).
* HDR10: [-hevc-pq.mp4](../chroma_siting_player_chart_420-hevc-pq.mp4) (untagged),
  [-hevc-pq-left.mp4](../chroma_siting_player_chart_420-hevc-pq-left.mp4),
  [-hevc-pq-topleft.mp4](../chroma_siting_player_chart_420-hevc-pq-topleft.mp4), with a lossless copy in
  [-pq-lossless.mkv](../chroma_siting_player_chart_420-pq-lossless.mkv). At 1920x1080 these need a display mode at
  the panel's native resolution, without HiDPI, to be shown at 100% on a laptop screen.
