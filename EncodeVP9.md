---
layout: default
nav_order: 4.6
title: VP9 Encoding
description: "VP9 encoding with libvpx-vp9 in FFmpeg: recommended flags, CRF and speed comparisons, and browser support."
parent: Codec Comparisons
---

# VP9

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

VP9 is an open-source, royalty-free codec developed by [Google](https://chromium.googlesource.com/webm/libvpx), and maintained as part of the [WebM Project](https://www.webmproject.org/code/). Its successor, AV1, is developed by the Alliance for Open Media (AOMedia). VP9 is reported to be 20-50% more efficient than H.264 (not measured by us).

For general FFmpeg information on VP9, see the [FFmpeg VP9 wiki](https://trac.ffmpeg.org/wiki/Encode/VP9); for HDR encoding, see [Google's VP9 HDR encoding guide](https://developers.google.com/media/vp9/hdr-encoding).

VP9 has browser support in (tested November and December 2026, see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)):

* Chrome - works on all configurations on macOS and Windows. On one Linux machine, 8-bit 4:2:0 showed wrong colors and 10-bit 4:2:0 gave no frame.
* Edge - works on all configurations (Windows and macOS).
* Firefox - works on all configurations except 12-bit RGB (Windows, macOS and Linux).
* Opera - not tested.
* Safari - on macOS, plays 4:2:0 at 10-bit, and at 8-bit with wrong colors; 4:2:2, 4:4:4, RGB and 12-bit fail to decode.
* iOS - Safari and Chrome on an iPad played no VP9 at all.

VP9 is supported in MP4 and WebM containers, but not in MOV.
VP9 supports an alpha channel (`yuva420p`) in WebM or MKV only: MP4 silently drops it. To decode the alpha, use `-c:v libvpx-vp9` before `-i`, since FFmpeg's built-in VP9 decoder ignores it (FFmpeg 6.1.6 and 9.1).

Outside the web browser, VP9 is reported to be supported in DaVinci Resolve (macOS read/write, Windows read-only), Houdini, Blender, FFmpeg and VLC (not tested by us).

The encoder we cover is [`libvpx-vp9`](#libvpx-vp9).

## libvpx-vp9

`libvpx-vp9` has a wide range of pixel formats (FFmpeg 6.1 to 9.1):
`yuv420p` `yuva420p` `yuv422p` `yuv440p` `yuv444p` `yuv420p10le` `yuv422p10le` `yuv440p10le` `yuv444p10le` `yuv420p12le` `yuv422p12le` `yuv440p12le` `yuv444p12le` `gbrp` `gbrp10le` `gbrp12le`

From FFmpeg 8.1 it also accepts alpha versions of the other layouts and depths (`yuva422p`, `yuva444p`, `yuva420p10le`, `yuva422p10le`, `yuva444p10le`, `yuva444p12le`, `gbrap`, `gbrap10le`, `gbrap12le`), but only with `-strict experimental`.

Example encoding:

<!---
name: test_vp9
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command (chip chart p99 3, mean 0.317;
     # bars p99 1, mean 0.019; 6.1.6 and 9.1, 2026-12-11). The same command with scale (white +3.54 chip chart, +2.99
     # bars), or with no filter, fails.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 4
     - assert: less
       value: mean_error_10bit
       less: 0.4
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: iec61966-2-1
     - assert: stringmatch
       value: colr
       string: nclx 1/13/1 tv
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libvpx-vp9 \
   -pix_fmt yuv420p10le -crf 22 -cpu-used 2 -row-mt 1 -quality good -b:v 0 \
   -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
   -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1  \
     -y outputfile.mp4
```

## Recommended Flags

```console
-crf 22 -quality good -b:v 0  -cpu-used 2 -row-mt 1 
```

| Flag | Description |
| --- | --- |
| **`-crf 22`** | The constant quality rate factor, similar to H.264's. The scale is 0-63 (`libx264`: 0-51), so the same number gives a different quality; see the [mapping below](#crf-comparison). |
| `-quality good` | The default. `-quality best` ignores `-cpu-used`, and in our test was about 15 times slower than `-cpu-used 2` for 0.1 more VMAF, about the same quality as `good` with `-cpu-used 0` (FFmpeg 6.1.6 and 9.1). |
| `-b:v 0` | Since FFmpeg 4.3 the bit-rate defaults to 0, so `-crf` alone already gives constant quality and `-b:v 0` changes nothing (it is kept for older versions). With a non-zero `-b:v`, `-crf` becomes constrained quality: constant quality, capped at that bit-rate. |
| `-cpu-used 2` | Sets how efficient the compression will be. The default is 1 (FFmpeg 6.1.6 to 9.1). Raising it increases encoding speed at some cost to quality and rate control accuracy (see below). |
| `-row-mt 1` | Enables row-based multithreading (see [here](https://trac.ffmpeg.org/wiki/Encode/VP9#rowmt)) which is not enabled by default. |

It's possible you might want to change the [GOP](https://aws.amazon.com/blogs/media/part-1-back-to-basics-gops-explained/#:~:text=Simply%20put%2C%20a%20GOP%20is,30%20frames%2C%20or%201%20second.) values (changed with the `-g` flag): by default `libvpx` puts a keyframe every 128 frames (FFmpeg 6.1.6 and 9.0.2). With very short GOPs, VP9 behaves differently from `libx264`: at `-g 1` it encoded about 50% slower than at the default, where `libx264` got faster, and the file grew more (2.9 times against 2.3 times; FFmpeg 6.1.6, synthetic test).

### CRF Comparison

Below is a comparison of different CRF values, with `-b:v 0`, `-quality good`, `-cpu-used 2` and `-row-mt 1` (10-bit, FFmpeg 9.0.2).

If you are trying to map crf values from H.264, [VS_Fan](http://forum.doom9.net/showthread.php?p=1940750) proposed this remapping formula:

```text
vp9_crf (x264_crf) = 1.98 * x264_crf - 14.46
```

| ![](enctests/reference-results/vp9-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/vp9-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/vp9-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp9-crf-test-psnr_y_harmonic_mean.png) CRF values against PSNR Y harmonic mean. |

### Speed Comparison

Below is a comparison of different speed rates, with and without `-row-mt 1`, with `-crf 22`, `-b:v 0` and `-quality good` (10-bit, FFmpeg 9.0.2).

This shows that `-row-mt 1` gives an almost identical result and is about twice as fast at every speed (1.7 to 2.5 times).
At this CRF value, even `-cpu-used 4` still gives good quality: compared with `-cpu-used 0` it was 4 to 6 times faster,
for 0.3 to 0.6 dB less PSNR and files 8 to 12% larger (both with `-row-mt 1`).

| ![](enctests/reference-results/vp9-speed-tests-encode_time.png)  Speed values against encoding time. |
| ![](enctests/reference-results/vp9-speed-tests-filesize.png) Speed values against file size. |
| ![](enctests/reference-results/vp9-speed-tests-vmaf_harmonic_mean.png) Speed values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp9-speed-tests-psnr_y_harmonic_mean.png) Speed values against PSNR Y harmonic mean. |
