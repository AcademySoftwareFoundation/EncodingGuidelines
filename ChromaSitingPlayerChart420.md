---
layout: default
title: Chroma Siting 4:2:0 Player Chart
description: "A test chart that shows where a player places 4:2:0 chroma, across and down, and whether it reads the file's label."
nav_order: 0.5
parent: Chroma Siting Tests
grand_parent: Test Output
---

# Chroma Siting 4:2:0 Player Chart: Where Does the Player Put the Chroma?

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

**[Open the chart viewer](sourceimages/chroma_siting_check/view_420_chart.html)** to go through the files in a
browser. For a desktop player, open the files below at 100%.

This is the place to start when checking a player with 4:2:0 video, which is almost everything: H.264, HEVC and AV1
for the web, review and delivery. The chart does not just say whether the player is right. Its bands show which
siting the player actually uses, across and down, whatever the file says, so a wrong result says what is wrong.
Copies of the chart with different labels show whether the player reads the label. And a screenshot of the
player can be measured, so a result does not rest on the eye alone.

The [Chroma Siting Check](sourceimages/chroma_siting_check/README.html) files then cover more formats (AV1, VP9,
JPEG and MJPEG, 4:2:2, rotated video) with a simpler blank-or-**WRONG** answer per label. The
[4:2:2 player chart](ChromaSitingPlayerChart.html) does the same job as this one for 4:2:2.

## The files

All 1920x1080, BT.709 limited range (BT.2020 PQ for HDR10), in `sourceimages/`. The pixels are the same in every
SDR file; only the encoding and the label differ.

| File | Codec | Label | A player that follows the label shows |
| :--- | :--- | :--- | :--- |
| [chroma_siting_player_chart_420-h264.mp4](sourceimages/chroma_siting_player_chart_420-h264.mp4) | H.264 8-bit | none (`left`) | Across co-sited, down centered |
| [-hevc.mp4](sourceimages/chroma_siting_player_chart_420-hevc.mp4) | HEVC Main 10 | `left` | Across co-sited, down centered |
| [-h264-10bit.mp4](sourceimages/chroma_siting_player_chart_420-h264-10bit.mp4) | H.264 10-bit | none (`left`) | Across co-sited, down centered |
| [-hevc-8bit.mp4](sourceimages/chroma_siting_player_chart_420-hevc-8bit.mp4) | HEVC 8-bit | `left` | Across co-sited, down centered |
| [-hevc-topleft.mp4](sourceimages/chroma_siting_player_chart_420-hevc-topleft.mp4), [-h264-topleft.mp4](sourceimages/chroma_siting_player_chart_420-h264-topleft.mp4), [-h264-10bit-topleft.mp4](sourceimages/chroma_siting_player_chart_420-h264-10bit-topleft.mp4) | HEVC, H.264 8- and 10-bit | `topleft` | Co-sited both ways |
| [-hevc-center.mp4](sourceimages/chroma_siting_player_chart_420-hevc-center.mp4), [-h264-center.mp4](sourceimages/chroma_siting_player_chart_420-h264-center.mp4), [-h264-10bit-center.mp4](sourceimages/chroma_siting_player_chart_420-h264-10bit-center.mp4) | HEVC, H.264 8- and 10-bit | `center` | Centered both ways |
| [-hevc-pq.mp4](sourceimages/chroma_siting_player_chart_420-hevc-pq.mp4), [-hevc-pq-left.mp4](sourceimages/chroma_siting_player_chart_420-hevc-pq-left.mp4) | HDR10 HEVC | none, `left` | Across co-sited, down centered |
| [-hevc-pq-topleft.mp4](sourceimages/chroma_siting_player_chart_420-hevc-pq-topleft.mp4) | HDR10 HEVC | `topleft` | Co-sited both ways |

Lossless copies are in [-lossless.mkv](sourceimages/chroma_siting_player_chart_420-lossless.mkv) and
[-pq-lossless.mkv](sourceimages/chroma_siting_player_chart_420-pq-lossless.mkv). The files are made by
[make_chroma_siting_player_chart_420.py](sourceimages/make_chroma_siting_player_chart_420.py), which builds the
Y'CbCr directly, so no converter decides where the chroma goes. Decoded without any color conversion and
upsampled in numpy for each siting, the expected bands measure 0.3 to 3 against about 100 to 300 for the wrong ones,
and `zscale` gives the same. A wrong band is the player, not the file. Do not re-encode them: compression blurs the one-pixel
stripes.

## Reading the chart

1. **Show it at 100%**: one video pixel per screen pixel. The viewer does this for you. In a desktop player use
   "actual size" or 1:1, not "fit". From a distance, the two halves of the patch at the top right should look
   equally bright.
2. **Step back**, or look from across the room. Each band is a checkerboard of striped blocks. In each direction,
   one band should turn into a flat field, and which one says what the player does:

| Band | Flat when the player treats the chroma as | Right for |
| :--- | :--- | :--- |
| Across: co-sited | co-sited across | H.264, HEVC, AV1 and BT.2020 4:2:0 |
| Across: centered | centered across (also sample repeat) | JPEG, MPEG-1 |
| Down: centered ("left") | centered down | H.264, HEVC and AV1 by default (FFmpeg's `left`) |
| Down: co-sited ("topleft") | co-sited down | BT.2020, and files tagged `topleft` |

| `zscale`: across co-sited, down centered | libswscale on 9.0: centered both ways |
| :--- | :--- |
| ![The 4:2:0 chart from a distance, decoded with zscale](static/chroma-siting/player_chart_420_distance_zscale.png) | ![The 4:2:0 chart from a distance, decoded with libswscale](static/chroma-siting/player_chart_420_distance_libswscale.png) |

These are pictures of the result, already converted to RGB, so they look the same in any viewer. The test is the
video files.

Close up, every band is one-pixel stripes, in every file: that is the chart. Only what it looks like from a
distance matters. If both bands in a direction look flat, or neither does, the player is doing something else, such
as placing the chroma between the two positions.

### In a browser

The [chart viewer](sourceimages/chroma_siting_check/view_420_chart.html) steps through the files at 1:1, asks which
band is flat in each direction, and says which siting the browser used and whether that matches the label, with a
simulated picture of each siting. It records your answers per screen and can send them to us. It needs the display
link check from the [Chroma Siting Check viewer](sourceimages/chroma_siting_check/view.html#link.png) first, on the
same screen: a graphics card or cable that sends 4:2:2 or 4:2:0 to the screen spoils every result.

It warns when the OS is rescaling the screen (a scaled "looks like" mode on a Mac, which resamples everything and
makes the answers meaningless). It also has a **Magnify** control, which shows each video pixel as a block of 2, 3, 4
or 8 screen pixels without blending them. Under **Advanced** there are switches that change how the browser draws the
video, recorded with each answer.

### Measuring a screenshot

Take a screenshot of the player's window (on macOS, Shift-Command-4, then Space, then click the window), and measure
it:

```console
python tests/chroma_siting_player_chart.py --420 --capture shot.png
```

The band near 0 in each direction is what the player does. A screenshot shows what the player and the OS put
together, before the display hardware. On a high-density screen, a player that shows the chart at 2x still gives
the right answer (VLC and QuickTime Player did on a Mac), but one that shrinks it does not.

## How it works

Each band is a checkerboard of 120-pixel blocks with stripes in a four-pixel cycle: vertical stripes in the across
bands, horizontal in the down bands. The two kinds of block in a band are mirror images of each other, and the
mirror is placed so that it falls on a chroma sample (in the co-sited bands) or halfway between two (in the
centered bands). A player that rebuilds the chroma with that siting, using any symmetric filter, makes the two blocks
exact mirror images, with the same pixels, so the band is flat whatever the display or a view transform does to each
pixel. Any other siting pairs luma and chroma differently in the two blocks, and they differ in brightness or color
once the eye averages them. The colors were chosen so that a wrong band differs from the right one by a clearly
visible amount, with every pixel in gamut;
[`chroma_siting_420_colours.py`](sourceimages/chroma_siting_420_colours.py) checks them.

Enlarging the picture by a whole number keeps the mirror, so the right band stays flat. Shrinking it averages code
values before the display turns them into light, which flattens the wrong bands too: hence the scale check.

## Results

| Player | What it does | Reads the label? |
| :--- | :--- | :--- |
| Safari 26.6.2, QuickTime Player 10.5 (macOS 26.6.2) | Follows the label, except H.264 `topleft`, which comes out centered both ways. HDR10 untagged or `left`: down neither centered nor co-sited | Yes, except H.264 `topleft` |
| Chrome (macOS, December 2026) | As Safari (an earlier version, 156, showed 10-bit H.264 centered across). When Chrome draws the video itself (a CSS filter on the video), centered both ways for every file | As Safari |
| IINA 1.5.1 (macOS) | Follows the label, including H.264 `topleft` | Yes |
| VLC 3.0.24 (macOS; HEVC 10-bit only) | Centered both ways | No |
| Chrome 158 (Windows 11, NVIDIA, one screen), by eye | SDR: across co-sited, down centered for every file. HDR10: centered both ways | No |

The H.264 `topleft` failure on a Mac comes from macOS: AVFoundation reports H.264's `chroma_sample_loc_type` 2 as
Center (and HEVC's as TopLeft), and the players that use it follow that. IINA reads the label through FFmpeg.
[`tests/chroma_location_avfoundation.swift`](tests/chroma_location_avfoundation.swift) shows what macOS reports.

The per-file results, with the check files and the other players, are in the
[Chroma Siting Check results](sourceimages/chroma_siting_check/README.html#players), and the summary for all players and
converters in [Chroma Siting](ChromaSiting.html#what-we-found).
