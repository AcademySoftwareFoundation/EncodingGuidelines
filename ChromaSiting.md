---
layout: default
title: Chroma Siting
description: "Where 4:2:2 and 4:2:0 chroma samples should sit, which converters and players get it wrong, and how to set it with zscale."
nav_order: 5.6
parent: Encoding Overview
---

# Chroma Siting

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

{: .highlight }
> **In short:** convert with `zscale` and leave its chroma location at the default. That co-sites the chroma
> horizontally (and centers it vertically for 4:2:0), which is what 4:2:2 and SDR H.264/HEVC/AV1 4:2:0 expect.
> `scale` (libswscale) centers it, half a pixel off, on every FFmpeg version we tested. For HDR10 (BT.2020 PQ)
> 4:2:0, use `chromal=topleft` instead, unless the delivery specification asks for `left`; for JPEG and MJPEG
> 4:2:0 or 4:2:2, use `chromal=center`. See the [Summary](#summary).
>
> That so many players get this wrong unnoticed suggests the effect is subtle. It is
> still worth getting right, and following the practices on this page removes the errors you control.

When an image is converted to 4:2:2 or 4:2:0, there is only one chroma (color) sample for every two luma samples
across, and for 4:2:0 one for every two down. *Chroma siting* (or chroma sample location) is where each of
those chroma samples **sits** relative to the luma samples:

- **Co-sited**: the chroma sample sits on top of the even luma sample. This is what professional 4:2:2
  (SDI, ProRes, DNxHD/DNxHR) and H.264, HEVC and AV1 4:2:0 expect horizontally.
- **Centered**: the chroma sample sits half way between two luma samples. This is the JPEG/MPEG-1 convention.

Vertically, H.264/HEVC 4:2:0 puts the chroma half way between two rows, so the usual target for 4:2:0 is co-sited
horizontally and centered vertically. BT.2020 instead defines its 4:2:0 as co-sited in both directions, and
specifications disagree about which to use for UHD and HDR, and even for HD; see
[What specifications ask for](#what-specifications-ask-for).

**In FFmpeg, and in tools that follow it** (`zscale`, VapourSynth, mpv and others), these positions have names,
which this page uses too:

| FFmpeg name | Horizontally | Vertically (4:2:0 only) | Typical of |
| :--- | :--- | :--- | :--- |
| `left` | co-sited | centered | H.264/HEVC/AV1 4:2:0 (the default), MPEG-2 4:2:0 |
| `topleft` | co-sited | co-sited | BT.2020 4:2:0 |
| `center` | centered | centered | JPEG, MPEG-1 |

![Where the chroma sample sits in each 2x2 block of luma samples: left, on the left column half way between the two rows; topleft, on the top-left luma sample; center, in the middle of the four; 4:2:2, on the left luma sample of each row](static/chroma-siting/siting_positions.svg)

For 4:2:2, which has a chroma sample on every row, `left` and
`topleft` are the same position. The names are FFmpeg's: the standards describe the positions in words or numbers
instead (see [Where this is specified](ChromaSitingTests.html#where-this-is-specified)). "Left" only describes the horizontal
position; that it also means vertically centered is FFmpeg's convention, taken from MPEG-2 and H.264.

If the converter puts the chroma in one place and the player assumes another, the color is shifted half a pixel
against the detail. It is subtle (a fraction of a pixel on color edges) but systematic, and it accumulates
over round trips. For 4:2:2 the position is agreed (co-sited), so a file needs no label; it just has to be made
that way. For 4:2:0, H.264, HEVC and AV1 can say where the chroma is, but most players ignore what they say.

## Summary

- **Use `zscale` and leave its chroma location at the default**, in both directions of conversion; see the [recommended commands](FFmpegChanges.html#recommended-commands). **Do not use `scale` (libswscale)**, which is also what FFmpeg inserts when there is no filter: chroma siting is one of [several problems](FFmpegChanges.html#summary) with it.
- **4:2:2 needs no label**: every standard says co-sited, and ProRes, DNxHR and 4:2:2 H.264/HEVC have no field for it.
- **For 4:2:0, use `left` for SDR**, the default, which needs no label. **For HDR10 (BT.2020 PQ), use `topleft`** (`zscale`'s `chromal=topleft`, which also signals it): the HDR specifications point to it, and on a Mac, Safari, Chrome and QuickTime Player show it exactly right. Use `left` for HDR only when the delivery specification asks for it, as Dolby Vision profiles 5 and 8.1 do (see [What specifications ask for](#what-specifications-ask-for)).
- **JPEG and MJPEG are centered** in both directions, and have no field to say otherwise: every JPEG decoder assumes it. For 4:2:0 or 4:2:2 MJPEG (`yuvj420p`, `yuvj422p`), use `zscale`'s `chromal=center`; at its default, `zscale` co-sites the chroma, half a pixel off for every decoder (see [MJPEG](EncodeMJPEG.html#chroma-siting)). 4:4:4, which FFmpeg picks for MJPEG when there is no `-pix_fmt`, is not affected.
- **Players disagree**, and most ignore the chroma location tag. See [Checking a player by eye](#checking-a-player).

## What it looks like

The test chart has single-pixel blue lines on a gray background. It is converted to 4:2:2 and decoded again the way a
player would (assuming co-sited chroma), zoomed in. In each image, the columns are: the source, `zscale`,
`scale`, and `scale` with `out_chroma_loc=left` and `full_chroma_inp`. The bottom row is the difference from the
source, amplified 8 times.

Lines on **odd** columns:

![Single-pixel lines on odd columns, after converting to 4:2:2 and back](static/chroma-siting/reconstruction_odd.png)

With `zscale` (second column) the color error is spread evenly on either side of each line. With `scale` (third
column) it is all on the left: the line's color has moved half a pixel. The top row shows how subtle that is
at normal viewing; the difference row shows that it is there.

Lines on **even** columns look the same for all three, which is why this is easy to miss:

![Single-pixel lines on even columns, after converting to 4:2:2 and back](static/chroma-siting/reconstruction_even.png)

### Over repeated round trips {#round-trips}

The error is small once, but it adds up: material is often converted to Y'CbCr and back several times, for example
rendered, reviewed, graded and delivered. Here a small image goes through 1, 5 and 10 round trips of RGB to 4:2:2
10-bit and back, all with `zscale`, so the siting is the only difference. On the left the encoder writes co-sited
chroma and the player assumes co-sited. On the right the encoder writes centered chroma, as libswscale does, and the
player still assumes co-sited, as players do for 4:2:2:

![Colored text and lines after 1, 5 and 10 round trips to 4:2:2: with the right siting the color softens but stays on the detail; with the wrong siting it slides to the left of the text and lines, further each time](static/chroma-siting/generations.png)

| Round trips | Color moved left, right siting | Color moved left, wrong siting |
| :--- | ---: | ---: |
| 1 | 0.04 px | 0.54 px |
| 5 | 0.03 px | 2.51 px |
| 10 | 0.02 px | 4.00 px |

Some softening is unavoidable with 4:2:2 either way. With the wrong siting the color also moves about half a pixel to
the left each time, and after a few round trips it is visibly off the detail. Smooth gradients hardly change; siting
errors show on sharp color edges, fine colored lines and colored text. Made with
`tests/chroma_siting_generations.py`; the results were identical on FFmpeg 6.1.6, 9.0.2 and 9.1 (zoomed 3 times with nearest neighbor).

## Where chroma siting is recorded

The chroma location can be recorded in these places ([each codec and container](ChromaSitingTests.html#recorded-details)):

- **H.264, HEVC and AV1** have a field, for 4:2:0 only.
- **ProRes and DNxHD/DNxHR** have none, and MOV and MP4 add nothing to what the codec stream carries.
- **Matroska and WebM** record it for every codec, and FFmpeg reads it back.
- **MXF** records it, but FFmpeg does not read it back.

Where there is no field (ProRes and DNxHR in MOV, any 4:2:2 H.264 or HEVC), none is needed: 4:2:2 is co-sited by
every standard, so it has to be made co-sited. Note that `ffprobe`'s `chroma_location` is not always what is in the
file: for H.264 it shows `left` when nothing is written, even for 4:2:2, and for AV1 in MP4 it showed `unspecified`
even when the stream had `left`.

**For 4:2:2 MXF, leave `zscale`'s chroma location at its default** (or use `topleft`), which gives the correct
`ColorSiting` of 0; do not set it to `left`. DNxHR in MXF made with `scale` is labeled co-sited while its chroma is
centered, so the file states the wrong thing; see [DNxHR in MXF](ChromaSitingTests.html#dnxhr-in-mxf).

## What specifications ask for {#what-specifications-ask-for}

For 4:2:2 there is no disagreement: it is co-sited, and in ProRes, DNxHR and 4:2:2 H.264/HEVC there is nowhere to
say otherwise. For 4:2:0 the choice is between `left` (H.264/HEVC VUI type 0, co-sited horizontally and centered
vertically) and `topleft` (type 2, co-sited both ways). Most of the specifications that choose are written for a
particular kind of device, and they do not agree:

| Specification | Applies to | 4:2:0 siting |
| :--- | :--- | :--- |
| ITU-T H.264 / H.265, Annex E | Every H.264/HEVC decoder | `left` (0) when nothing is signaled. H.265 recommends `topleft` (2) for BT.2020 and BT.2100 4:2:0 video: "chroma_loc_info_present_flag should be equal to 1, and chroma_sample_loc_type_top_field and chroma_sample_loc_type_bottom_field should both be equal to 2" (H.265 V10, 07/2024, Annex E). [Dolby](https://ott.dolby.com/OnDelKits/Dolby_Vision_Online_Delivery_Kit/v1/Documentation/Specs/Visio_Profiles/help_files/topics/c_dovi_profiles_public.html) and 3GPP date this to the 2018 edition |
| [ITU-T H.Sup19](https://www.itu.int/epublications/publication/itu-t-h-suppl-19-2021-04-usage-of-video-signal-type-code-points) / ISO/IEC TR 23091-4, typical values | Guidance, summarizing the delivery specifications | `left` (0) for SD and HD, `topleft` (2) for UHD with wide color gamut |
| [DVB, ETSI TS 101 154](https://www.etsi.org/deliver/etsi_ts/101100_101199/101154/02.09.01_60/ts_101154v020901p.pdf) V2.9.1, clause 5.14.1.5.3 (HEVC) | Broadcast receivers and set-top boxes in Europe and most of the world outside the Americas, Japan and Korea | The siting **shall** be signaled; recommends `left` (0) for progressive BT.709 and `topleft` (2) for progressive BT.2020. (For H.264 it recommends 0.) |
| [ATSC 3.0, A/341:2024](https://www.atsc.org/wp-content/uploads/2024/04/A341-2024-04-Video-HEVC.pdf), section 6.2.3.2 | Broadcast receivers ("NextGen TV") in the US and Korea | **`topleft` (2), required for all progressive video**, including 1080p and 720p BT.709 SDR. `left` (0) for legacy SD and interlaced HD ([Amendment 1](https://www.atsc.org/wp-content/uploads/2022/09/A341-2022-03-Amendment-No-1.pdf), 2022) |
| Blu-ray Disc (BD-ROM Part 3) | HD Blu-ray (H.264, VC-1, MPEG-2) and Ultra HD Blu-ray (HEVC) players | The specifications are not public. H.Sup19 cites BD-ROM Part 3 v3.2 for `topleft` (2) in UHD wide color gamut, and Dolby's profile 7 (the Ultra HD Blu-ray profile) defaults to `topleft`. [Encoder users report](https://forum.doom9.org/archive/index.php/t-175042.html) that a BT.2020 disc must signal 2 and a BT.709 one may use 0 or 2. For HD Blu-ray we have found nothing beyond the H.264/MPEG-2 default, `left` |
| [Dolby Vision profiles](https://ott.dolby.com/OnDelKits/Dolby_Vision_Online_Delivery_Kit/v1/Documentation/Specs/Visio_Profiles/help_files/topics/c_dovi_profiles_public.html) | Dolby Vision devices: profile 5 and 8.1 for streaming, 7 for Ultra HD Blu-ray, 8.4 for HLG | Either, but the VUI must say so unless it is `left`. Default `left` (0) for profile 5 ("all commercially produced profile 5 ... bitstreams have used center-left siting"), for the HDR10 base layer of profile 8.1 and for the DVB HLG base layer of 8.4; `topleft` (2) for profile 7 and for the ARIB (Japanese broadcast) HLG base layer of 8.4 |
| [Apple HLS authoring specification](https://developer.apple.com/documentation/http-live-streaming/hls-authoring-specification-for-apple-devices) | Streaming to Apple devices | Says nothing about siting, so `left`, the H.264/HEVC default |

Where they disagree:

- **HD:** a 1080p BT.709 HEVC stream for ATSC 3.0 must be `topleft`; the same stream for DVB is recommended to be
  `left`, which is also what H.264/HEVC readers assume when nothing is signaled.
- **HDR10 and HLG:** H.265, DVB, ATSC and Ultra HD Blu-ray point to `topleft` for BT.2020/BT.2100, but most
  streaming HDR (Dolby Vision profile 5, and the HDR10 base layer of profile 8.1) is `left`, and Dolby's own
  default for a DVB HLG base layer is `left` where DVB recommends `topleft`.
- **Players:** Dolby notes that `topleft` is checked when a Dolby Vision chip is approved, but not when a device
  is. A player that ignores the VUI treats `topleft` material as `left`, and puts the chroma half a line too
  low, as Firefox does. The reverse also happens: on a Mac, Safari 26.6, Chrome 157 and QuickTime Player showed
  HDR10 HEVC tagged `topleft` exactly right, but untagged or `left` HDR10 neither centered nor co-sited down, though
  the same SDR files were right ([measured](sourceimages/chroma_siting_check/README.html#players)). Firefox on
  the same Mac showed `left` HDR10 right and `topleft` half a line too low, and Chrome on Windows got HDR10 wrong
  whatever the tag. To check a player or TV, there are HDR10 copies of the
  [4:2:0 chart](ChromaSitingPlayerChart420.html) with and without the `topleft` tag.

So for SDR that is not going to a broadcaster or onto a disc with its own specification (review files, web
and streaming, files played on desktops and phones), use `left`, the `zscale` default. Use `topleft` when the
delivery specification asks for it: ATSC 3.0, Ultra HD Blu-ray, and BT.2020 HEVC for DVB.

For HDR10 (BT.2020 PQ) 4:2:0, use `topleft`, review files included. H.265, DVB, ATSC 3.0 and Ultra HD Blu-ray
point to it, and the Mac players most used to review HDR (Safari, Chrome and QuickTime Player) show it exactly
right, where they blur `left`. Use `left` only when the delivery specification asks for it, as most streaming HDR
does (Dolby Vision profile 5 and the HDR10 base layer of profile 8.1). For HLG we have no player measurements and
the specifications disagree, so follow the delivery specification.

### Should the siting always be signaled? {#signalling}

Signaling it is usually safe, but it is not enough on its own:

- **Many players ignore the tag** (see [What we found](#what-we-found)): Firefox, OpenRV, VLC 3, xStudio and
  Chrome on Windows. `zscale` and IINA followed it every time; Safari, Chrome and QuickTime Player on a Mac followed
  it except for H.264 `topleft`. So for SDR the pixels have to be where players assume, `left`, unless a
  specification says otherwise.
- **Signaling `left` costs nothing**, and DVB requires it for HEVC. It is not needed
  elsewhere, since `left` is what H.264/HEVC readers assume when nothing is written. In every player we tried, an
  untagged file and one tagged `left` looked the same.
- **Signaling `topleft` is essential**: without it every reader assumes `left`. Only a player that reads the tag
  shows it correctly; for HDR10 HEVC on a Mac, Safari, Chrome and QuickTime Player do.
- **Do not use `topleft` for H.264 that may be played on a Mac.** macOS reads H.264's `topleft` tag as centered,
  so Safari, Chrome and QuickTime Player show the chroma centered both ways: wrong across and down, where with no tag
  it would be wrong only down. HEVC's `topleft` tag is read correctly.
- **It can only be signaled for 4:2:0 H.264, HEVC and AV1, and in Matroska.** For ProRes, DNxHR and any 4:2:2 in
  MOV or MP4 there is nothing to set; co-siting the chroma is all you can do (see
  [Where chroma siting is recorded](#where-chroma-siting-is-recorded)).

A label that disagrees with the pixels is worse than no label, so **set the siting on the conversion** with
`zscale`'s `chromal`. That puts the chroma there and labels the frames, and the encoder writes the label (for
BT.2020, use the matching `matrix` and primaries as well):

```console
ffmpeg -i input.%04d.png -vf "zscale=matrix=709:range=limited:chromal=left:filter=lanczos,format=yuv420p10le,setparams=color_primaries=bt709:color_trc=iec61966-2-1" -c:v libx265 -crf 18 -colorspace bt709 output.mp4
```

What we measured, with `libx265` and `libx264` 4:2:0 on FFmpeg 6.1.6, 7.1.5, 8.1, 9.0.2 and 9.1:

| Command | Pixels | What is written |
| :--- | :--- | :--- |
| `zscale` with no `chromal` | `left` | Nothing (the frames carry no location), which readers take as `left` |
| `zscale=...:chromal=left` | `left` | `libx265`: type 0. `libx264`: nothing, because x264 never writes type 0, even with `-x264-params chromaloc=0` |
| `zscale=...:chromal=topleft` | `topleft` (measured 0.00 px horizontally, 0.02 vertically) | Type 2 with both encoders |
| `scale` | Centered | Nothing, so it is read as `left`: half a pixel off |

The options that only set the label do not move the chroma, so with `scale`, or with `zscale` at its default and
a `topleft` label, they give a file whose label is wrong:

- **`-chroma_sample_location`** relabeled the frames without converting on 6.1.6, 8.1 and 9.0.2, was ignored on
  7.1.5, and from 9.1 makes `zscale` convert to it. Do not rely on it.
- **`setparams=chroma_location=`** (FFmpeg 7.1 and later) only relabels.
- **`-x265-params chromaloc=`** overrides what `libx265` writes, whatever the pixels are.

FFmpeg's wrappers for `libx264`, `libx265`, `libsvtav1` and the VAAPI/Vulkan H.264 encoders pass the location on;
`libaom-av1` writes unknown ([measured](ChromaSitingTests.html#recorded-details)), and the VideoToolbox and NVENC
wrappers have no code to pass it on (from the FFmpeg source; not measured).

To check what a file says, read the bitstream, because `ffprobe`'s `chroma_location` shows a default when nothing is
written:

```console
ffmpeg -i output.mp4 -c copy -bsf:v trace_headers -f null - 2>&1 | grep -E "chroma_loc_info_present_flag|chroma_sample_loc_type|chroma_sample_position"
```

For H.264/HEVC, `chroma_loc_info_present_flag` 0 (or no line) means nothing is written; 1 is followed by the
type. For AV1, `chroma_sample_position` is 0 (unknown), 1 (`left`) or 2 (`topleft`). In 4:2:2 MXF, `topleft` is
also the value that gives the correct `ColorSiting` (see [DNxHR in MXF](ChromaSitingTests.html#dnxhr-in-mxf)).

## Reading back to RGB {#reading-back-to-rgb}

When FFmpeg converts 4:2:2 or 4:2:0 to RGB, for example to make review stills from a ProRes or H.264 file, it has
to know where the chroma samples are before it can interpolate them. `zscale` reads the file's chroma location and
assumes co-sited when there is none, which is correct. libswscale (the `scale` filter, or no filter) assumes centered whatever
the file says, on every release up to 9.0 (tested from 6.1). From 9.1 it follows the tag if there is one, and
still assumes centered if there is not ([measurements](ChromaSitingTests.html#reading-back-results)).

So a co-sited file (every ProRes, DNxHR and 4:2:2 H.264/HEVC file, and most 4:2:0 H.264/HEVC), converted
to RGB without a filter comes out half a pixel off on every version. From 9.1 that is fixed only
for files that carry a chroma location, which in MOV and MP4 is only 4:2:0 H.264/HEVC with a non-default
location (see [Where chroma siting is recorded](#where-chroma-siting-is-recorded)). The same goes for 4:2:0 AV1
and VP9 with no chroma location, whose decoders, unlike H.264's and HEVC's, report none, and for every VP9 MP4,
since FFmpeg does not read the `vpcC` box ([measured on 9.1](sourceimages/chroma_siting_check/README.html#ffmpeg)).
Use `zscale`:

```console
ffmpeg -i input.mov -frames:v 1 -vf "zscale,format=gbrp16le" -pix_fmt rgb48be frame.png
```

`format=gbrp16le` keeps the conversion in `zscale` (it outputs planar RGB; the repack to `rgb48be` for PNG is
lossless). `zscale` needs the file's matrix to be tagged; for an untagged file give it with
`zscale=matrixin=709:rangein=limited`. The matrix and range accuracy of the conversion, and what happens with
untagged files, are covered in [FFmpeg Version Changes](FFmpegChanges.html#ycbcr-to-rgb).

## Checking a player by eye {#checking-a-player}

Most players and browsers cannot be measured from a script, so there are test files you look at instead. Each set has
its own page with the files, how they work and the results.

### Quick guide: what should I see? {#quick-guide}

Start with the [4:2:0 player chart](ChromaSitingPlayerChart420.html): in a browser, open
[the chart viewer](sourceimages/chroma_siting_check/view_420_chart.html). It shows which siting the player uses,
and copies with different labels show whether it reads them. Then the
[Chroma Siting Check](sourceimages/chroma_siting_check/README.html) files, one small file per label, codec and
orientation, cover more formats, including AV1, VP9, JPEG, 4:2:2 and rotated video
([viewer page](sourceimages/chroma_siting_check/view.html)). Use the others to find out more.

| Test | Open | Correct | Not correct |
| :--- | :--- | :--- | :--- |
| [4:2:0 player chart](ChromaSitingPlayerChart420.html) | `chroma_siting_player_chart_420-hevc.mp4` (`left`), or the `-topleft` and `-center` copies | Across: only "co-sited" is a flat field. Down: only "centered" (for `-topleft`, only "co-sited") | A different band is flat: the player assumes that siting instead. Both or neither flat: it is doing something else |
| [Check files](sourceimages/chroma_siting_check/README.html) | `chroma_siting_check_420-hevc-left.mp4`, or any other | Every panel is a flat field from a distance | The word **WRONG** shows: the player does not follow the label. Across: the color is half a pixel to the right (or left). Down: half a line up or down |
| [4:2:2 player chart](ChromaSitingPlayerChart.html) | `chroma_siting_player_chart_422-prores.mov` or `-hevc.mp4` | Only the top band, "Co-sited", is a flat field | A different band is flat: the player assumes that instead. None flat: it is doing something else |
| [4:2:2 pixel chart](ChromaSitingPixelChart.html) | `chroma_siting_pixel_chart_422-10bit.mkv` | One strong column of color directly under each long tick, with a fainter column either side | The color is off to the right of the tick: two strong columns starting at the tick (centered, or sample repeat) |
| [4:2:0 pixel chart](ChromaSitingPixelChart.html) | `chroma_siting_pixel_chart_420-10bit.mkv` | Across, as for 4:2:2. Down, two equally strong rows: the row of the long tick on the left and the row below it | The color is off to the right of the top ruler's tick. Centered on the left ruler's tick row: the player assumes `topleft` |

Three things catch people out:

- **The check files and player charts only work at exactly 100%**, viewed from a distance. Their scale check patch,
  top right, should have two halves equally bright from a distance. If not, ignore the result.
- **The color of a flat field means nothing.** Only whether it is flat matters.
- **Pixel charts work at any zoom**, but in OpenRV stay on the default Linear filter. Flip against the matching
  `-reference.mkv` in the same player to compare, and judge where the color is centered, not how blocky it looks.

Zoomed in on one cell of a pixel chart, with lines through the long ticks. In 4:2:0 the correct color is centered on
the vertical line and straddles the row below the horizontal line:

![What correct and wrong look like on the pixel charts](static/chroma-siting/pixel_chart_guide.png)

A wrong result means fine color detail sits half a pixel to the right of the luma, or is softer than it should be.
The fault is in the player, not the file: these charts decode exactly in `zscale`.

### What we found

Measured on macOS 26 (Apple M2), at one image pixel per screen pixel. The [Chroma Siting Check](sourceimages/chroma_siting_check/README.html#players)
page has the results per file, and the [4:2:2 player chart](ChromaSitingPlayerChart.html#results) and
[pixel charts](ChromaSitingPixelChart.html#results) pages have theirs.

| Player or conversion | 4:2:2,<br>should be co-sited ([BT.709 item 4.3](https://www.itu.int/rec/R-REC-BT.709)) | Ordinary H.264/HEVC 4:2:0,<br>should be `left`: co-sited across, centered down ([H.264](https://www.itu.int/rec/T-REC-H.264)/[H.265](https://www.itu.int/rec/T-REC-H.265) Annex E default) | Reads the chroma location tag? |
| :--- | :--- | :--- | :--- |
| `zscale` | Correct | Correct | Yes |
| libswscale, up to 9.0 | **Centered, or sample repeat** | **Centered both ways** | No |
| Safari 26.6.2 | Correct for HEVC and H.264; **ProRes wrong** | Correct; **HDR10: down neither centered nor co-sited** | HEVC `topleft` and `center`, H.264 `center` (8- and 10-bit), HDR10 HEVC `topleft`: yes. **H.264 `topleft` (8- and 10-bit): no**, shown centered both ways |
| Chrome 156 and 157 | Correct for HEVC; **H.264 centered** | Correct, except **10-bit H.264 centered across**; **HDR10: down neither centered nor co-sited** | HEVC `topleft` and `center`, 8-bit H.264 `center`, HDR10 HEVC `topleft`: yes. **H.264 `topleft` (8- and 10-bit): no**, shown centered both ways |
| Firefox 152 (HDR10: 159) | **HEVC wrong**: chroma also lost vertically | Correct, including HDR10 | No |
| OpenRV 3.1.0 | **Centered** | **Centered both ways** | No |
| VLC 3.0.24 | not tested | **Centered both ways** | No |
| IINA 1.5.1 | not tested | Correct | HEVC `topleft` and `center`, H.264 `topleft`: yes |
| xStudio, with the [4:2:2 fix](https://github.com/AcademySoftwareFoundation/xstudio/pull/361) (not yet merged) | 10-bit correct; **8-bit sample repeat** | 10-bit correct; **8-bit centered across** | No |

xStudio 1.4.0 has the same results as the fixed build, except that in 10-bit only the left half of the picture is
interpolated.

QuickTime Player 10.5 (4:2:0 only, HEVC) behaves like Safari: correct, follows `topleft`, and for HDR10 is neither
centered nor co-sited down unless the file is tagged `topleft`. It also shows H.264 `topleft` centered both ways.

That H.264 `topleft` failure comes from macOS, not from the browsers: AVFoundation reports H.264's
`chroma_sample_loc_type` 2 as Center, and the same value in HEVC as TopLeft (macOS 26.6.2, measured with
[`tests/chroma_location_avfoundation.swift`](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/tests/chroma_location_avfoundation.swift)).
IINA, which reads the tag through FFmpeg, shows the same file correctly. So use `topleft` only for HEVC, as the
recommendations above do. VLC 3 ignores the tag and centers the chroma, so it shows ordinary H.264 and HEVC half a
pixel off horizontally; VLC and QuickTime Player were measured at 2x, which this chart tolerates.
