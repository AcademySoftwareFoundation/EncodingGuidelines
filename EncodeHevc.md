---
layout: default
nav_order: 4.2
title: HEVC/H.265 Encoding
description: "HEVC/H.265 encoding with libx265, VideoToolbox and NVENC in FFmpeg: recommended commands, CRF and preset comparisons, browser playback."
parent: Codec Comparisons
---

# HEVC/H.265 Encoding

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

HEVC/H.265 (High Efficiency Video Coding) is one of the replacements for H.264. It is commonly quoted as reducing file size by 25-50% compared to H.264 at the same quality (our tests below don't make a like-for-like comparison), and supports frame formats up to 8K (UHDTV). It also supports HDR; see [HDR Encoding](enctests/HDR_Encoding.html). For more options, see the [FFmpeg H.265 docs](https://trac.ffmpeg.org/wiki/Encode/H.265).

In our tests on macOS, Safari, Chrome and Firefox all played HEVC. On Windows, the Microsoft Store sells an HEVC decoding license (about $1), but Chrome and Edge did not need it. On the Windows machine we tested (NVIDIA RTX 5070 Ti), Chrome and Edge played HEVC before we installed it, and with it installed or disabled they gave the same results: Chrome played everything, and Edge only 4:2:0 at 8 and 10-bit. They decode HEVC on the GPU: with the browser's GPU acceleration disabled, Edge played no HEVC. Firefox on Windows, on a PC with an older NVIDIA GTX 980, played only some formats (see [Codecs reviewed](Encoding.html#encode)), and Chrome on Linux played none. Browsers generally rely on the operating system or GPU to decode HEVC, so support varies from machine to machine; see the note under [Codecs reviewed](Encoding.html#encode) and the [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html).

FFmpeg has several HEVC encoders, including:

* [`libx265`](#libx265)
* [`hevc_videotoolbox`](#hevc_videotoolbox) - Available on macOS via the VideoToolbox framework.
* [`hevc_nvenc`](#hevc_nvenc) - NVIDIA GPU encoder.
* `hevc_qsv` - Intel Quick Sync Video.

## libx265

Supported pixel formats (FFmpeg 6.0 to 9.0, x265 3.6):
yuv420p yuvj420p yuv422p yuvj422p yuv444p yuvj444p gbrp yuv420p10le yuv422p10le yuv444p10le gbrp10le yuv420p12le yuv422p12le yuv444p12le gbrp12le gray gray10le gray12le

From FFmpeg 8.0, with x265 4.0 or later built with alpha support, `yuva420p` and `yuva420p10le` are also listed.

Example encoding:

<!---
name: test_h265
sources: 
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command on the 16-bit chip chart: p99 4, mean 0.77 on FFmpeg 6.1.6 to 9.1; p99 6, mean 1.07 on an older 6.0 build (2026-12-09). The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 6.5
     - assert: less
       value: mean_error_10bit
       less: 1.15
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
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libx265 \
    -pix_fmt yuv420p10le -crf 22 -preset slow \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
    -tag:v hvc1 -movflags +faststart -y outputfile.mp4
```

| Flag | Description |
| -- | -- |
| `-preset slow` | One of `ultrafast`, `superfast`, `veryfast`, `faster`, `fast`, `medium`, `slow`, `slower`, `veryslow` or `placebo` |
| `-crf 22` | Similar to H.264. The default is 28, which is on the low-quality side |
| `-x265-params lossless=1` | Lossless encoding; `-crf 0` is not required |
| `-tag:v hvc1` | Tag the file as `hvc1`. Without it, FFmpeg writes `hev1`, which QuickTime Player will not open (MP4 or MOV, 8 and 10-bit). Safari played both `hev1` and `hvc1` (tested on macOS, December 2026). |
| `-profile:v main` | Usually leave it unset: x265 picks the profile from `-pix_fmt`. If you set it, it must match the pixel format: `main`, `main10` or `main12` for 4:2:0; `main422-10`, `main422-12`, `main444-8`, `main444-10` or `main444-12` for 4:2:2 and 4:4:4. With a mismatch (e.g. `main10` with `yuv422p10le`), nothing is written. |
| **-movflags +faststart** | `faststart` reorganizes the MP4 file so that playback can start without reading the whole file, which is useful for streaming. It rewrites the file, which can add a second or so. |
| **-vf "zscale=...,setparams=..."** | Convert the RGB images to BT.709 Y'CbCr with zscale and tag the result; see [FFmpeg zscale Filter](EncodeZscale.html). The `-color_*` flags are then unnecessary but harmless. |

## libx265 crf values

To help pick `-crf` values, we ran the [Test Framework](enctests/README.html) through some of the [reference media](enctests/sources/enc_sources/README.html).

To map `-crf` values from H.264, [VS_Fan](http://forum.doom9.net/showthread.php?p=1940750) proposed this formula:

```text
x265_crf(x264_crf) = 1.09 * x264_crf - 4.19
```

Our tests don't confirm it: at the same VMAF, the x265 CRF was about 2 to 3 higher than the x264 one, not lower. The two
sets of tests used different settings (the H.264 tests turn off deblocking), so treat both as rough guides.

| ![](enctests/reference-results/hevc-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/hevc-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/hevc-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |

## libx265 preset comparisons

The charts below compare preset values at `-crf 18`. `-preset medium` or `-preset slow` is enough: slower presets gain little.

| ![](enctests/reference-results/hevc-test-encode_time.png)  Preset values against encoding time. |
| ![](enctests/reference-results/hevc-test-filesize.png) Preset values against file size. |
| ![](enctests/reference-results/hevc-test-vmaf_harmonic_mean.png) Preset values against VMAF harmonic mean. |

## hevc_videotoolbox

Supported pixel formats (FFmpeg 8.0 to 9.1; 7.1 lacks `ayuv` and `p210le`):
nv12 yuv420p bgra ayuv p010le p210le

## hevc_nvenc

Supported pixel formats (FFmpeg 7.1 and earlier):
yuv420p nv12 p010le yuv444p p016le yuv444p16le bgr0 bgra rgb0 rgba x2rgb10le x2bgr10le gbrp gbrp16le cuda d3d11

FFmpeg 8.0 adds `yuv444p10msble` and `gbrp10msble`, and the 4:2:2 formats `nv16`, `p210` and `p216` (built with NVENC
SDK 13 headers); 9.0 adds `p012`, `p212` and `yuv444p12msble`.

See also:

* <https://gist.github.com/jbboehr/f487b659cac086b176703c718d797f3b>
* <https://superuser.com/questions/1296374/best-settings-for-ffmpeg-with-nvenc>
