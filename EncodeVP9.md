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

VP9 is an open-source, royalty-free codec developed by [Google](https://chromium.googlesource.com/webm/libvpx), and maintained as part of the [WebM Project](https://www.webmproject.org/code/). Its successor, AV1, is developed by the Alliance for Open Media (AOMedia). VP9 can be 20-50% more efficient than H.264.

For general FFmpeg information on VP9, see the [FFmpeg VP9 wiki](https://trac.ffmpeg.org/wiki/Encode/VP9); for HDR encoding, see [Google's VP9 HDR encoding guide](https://developers.google.com/media/vp9/hdr-encoding).

VP9 has browser support in (tested November and December 2026, see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)):

* Chrome - works on all configurations on macOS and Windows. On one Linux machine, 8-bit 4:2:0 showed wrong colors and 10-bit 4:2:0 gave no frame.
* Edge - works on all configurations (Windows and macOS).
* Firefox - works on all configurations except 12-bit RGB (Windows, macOS and Linux).
* Opera - works on all configurations (not retested).
* Safari - on macOS, plays 4:2:0 at 8-bit and 10-bit only; 4:2:2, 4:4:4, RGB and 12-bit fail to decode.
* iOS - Safari and Chrome on an iPad played no VP9 at all.

VP9 is supported in MP4 and WebM containers, but not in MOV.
VP9 does support an alpha channel (via the `yuva420p` pixel format).

Outside of the web browser, VP9 support is limited to DaVinci Resolve (macOS read/write, Windows read-only), Houdini, Blender, FFmpeg and VLC.

The encoder we cover is [`libvpx-vp9`](#libvpx-vp9).

## libvpx-vp9

`libvpx-vp9` has a wide range of pixel formats:
`yuv420p` `yuva420p` `yuv422p` `yuv440p` `yuv444p` `yuv420p10le` `yuv422p10le` `yuv440p10le` `yuv444p10le` `yuv420p12le` `yuv422p12le` `yuv440p12le` `yuv444p12le` `gbrp` `gbrp10le` `gbrp12le`

Example encoding:

<!---
name: test_vp9
sources: 
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command on both test charts, FFmpeg 6.0 and 9.0, 2026-10-26. The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 5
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
| **`-crf 22`** | The constant quality rate factor, similar to H.264's. The range differs slightly from H.264, so you may need to test. |
| `-quality good` | May need more testing, but so far `-quality best` increased encoding time without raising the VMAF score (already high at these CRF values). |
| `-b:v 0` | Unlike with H.264, you can set a constant quality rate factor unless it exceeds a specified bit-rate; if the bit-rate is set to 0, it ignores the bit-rate as a factor. |
| `-cpu-used 2` | Sets how efficient the compression will be. The default is 1 (FFmpeg 9.0). Raising it increases encoding speed at some cost to quality and rate control accuracy (see below). |
| `-row-mt 1` | Enables row-based multithreading (see [here](https://trac.ffmpeg.org/wiki/Encode/VP9#rowmt)) which is not enabled by default. |

It's possible you might want to change the [GOP](https://aws.amazon.com/blogs/media/part-1-back-to-basics-gops-explained/#:~:text=Simply%20put%2C%20a%20GOP%20is,30%20frames%2C%20or%201%20second.) values (changed with the `-g` flag): by default `libvpx` puts a keyframe every 128 frames (FFmpeg 6.1.6 and 9.0.2). Unlike H.264 and HEVC/H.265, VP9 behaves oddly with GOP values less than 10: the closer you get to 1, the longer the encoding takes and the larger the file, unlike other codecs.

### CRF Comparison

Below is a comparison of different CRF values, with `-b:v 0` and `-quality good`.

If you are trying to map crf values from H.264, [VS_Fan](http://forum.doom9.net/showthread.php?p=1940750) proposed this remapping formula:

```text
vp9_crf (x264_crf) = 1.98 * x264_crf - 14.46
```

| ![](enctests/reference-results/vp9-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/vp9-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/vp9-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp9-crf-test-psnr_y_harmonic_mean.png) CRF values against PSNR Y harmonic mean. |

### Speed Comparison

Below is a comparison of different speed rates, with and without `-row-mt 1`, with `-crf 22`, `-b:v 0` and `-quality good`.

This shows that `-row-mt` gives an almost identical result, and can be up to twice as fast (for `-cpu-used 0`).
At this CRF value, even `-cpu-used 4` still gives good quality.

| ![](enctests/reference-results/vp9-speed-tests-encode_time.png)  Speed values against encoding time. |
| ![](enctests/reference-results/vp9-speed-tests-filesize.png) Speed values against file size. |
| ![](enctests/reference-results/vp9-speed-tests-vmaf_harmonic_mean.png) Speed values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp9-speed-tests-psnr_y_harmonic_mean.png) Speed values against PSNR Y harmonic mean. |
