---
layout: default
nav_order: 4.1
title: H.264 Encoding
description: "H.264 encoding with libx264, VideoToolbox and NVENC in FFmpeg: recommended commands, CRF and preset comparisons, 10-bit and lossless."
parent: Codec Comparisons
---

# H.264 <a name="h264"></a>

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

This is the workhorse encoder for web review. FFmpeg supports it well, and hardware supports both encoding and decoding.

There are several H.264 encoders available:

* [x264](#x264) - the VideoLAN open-source H.264 library.
* [h264_nvenc](#nvidia-nvenc) - the NVIDIA hardware encoder.
* [h264_videotoolbox](#macos-videotoolbox) - the Apple H.264 encoder, macOS only.

## x264

x264 is a library developed by the [VideoLAN association](https://www.videolan.org/developers/x264.html). It is licensed under the GPL.

Supported pixel formats: `yuv420p`, `yuvj420p`, `yuv422p`, `yuvj422p`, `yuv444p`, `yuvj444p`, `nv12`, `nv16`, `nv21`, `yuv420p10le`, `yuv422p10le`, `yuv444p10le`, `nv20le`, `gray`, `gray10le`

For web browsers, use 4:2:0. In our tests (November and December 2026, see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)) Firefox on Windows played only 8-bit 4:2:0: 10-bit, 4:2:2 and 4:4:4 failed to decode. Firefox on macOS failed 4:4:4, and Firefox on Linux played no H.264 until FFmpeg was installed. Chrome, Edge and Safari played all of them, apart from 10-bit on one Linux Chrome machine, although 8-bit 4:2:0 showed slightly wrong colors in the check on Safari (macOS and iOS), Chrome on iOS and one Linux Chrome machine; see [H.264 Bitdepth](#h264-bitdepth) for 8-bit against 10-bit.

Example encoding (for more flags, see [the FFmpeg H.264 wiki](https://trac.ffmpeg.org/wiki/Encode/H.264)):

<!---
name: test_h264
sources: 
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command on the 16-bit chip chart: p99 3, mean 0.25 on FFmpeg 6.1.6 to 9.1; p99 4, mean 0.38 on an older 6.0 build (2026-12-09). The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 4.5
     - assert: less
       value: mean_error_10bit
       less: 0.45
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
ffmpeg -framerate 24 -start_number 100 -i inputfile.%04d.png -frames:v 200 -c:v libx264 \
        -pix_fmt yuv420p10le -crf 18 -preset slow \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -movflags +faststart -y outputfile.mp4
```

| Flag | Description |
| --- | --- |
| **-crf 18** | This is the constant rate factor, which controls quality (see: [https://slhck.info/video/2017/02/24/crf-guide.html](https://slhck.info/video/2017/02/24/crf-guide.html) ) where lower values are higher quality (`-crf 0` is not lossless at 10-bit; see [Lossless Encoding](#lossless-encoding)). The default is 23, which is a little low in quality; we recommend values closer to 18, at the expense of file size (see the [CRF comparison](#crf-comparison)). Use `-crf` rather than a fixed quantizer (`-qp`), except for lossless encoding (see [rate control](https://slhck.info/video/2017/03/01/rate-control.html)). |
| **-pix_fmt yuv420p10le** | 10-bit 4:2:0; see [H.264 Bitdepth](#h264-bitdepth). |
| **-preset slow** | [https://trac.ffmpeg.org/wiki/Encode/H.264#FAQ](https://trac.ffmpeg.org/wiki/Encode/H.264#FAQ); see the [preset comparison](#libx264-preset-comparisons) below. |
| **-movflags +faststart** | `faststart` reorganizes the MP4 file so that a player doesn't have to read the whole file to start playback, which is useful for streaming. It can add a second or so, since it rewrites the file. |
| **-vf "zscale=...,setparams=..."** | Convert the RGB images to BT.709 Y'CbCr with zscale and tag the result; see [FFmpeg zscale Filter](EncodeZscale.html). The `-color_*` flags are then not needed, but are harmless. |

### Tune Parameter

Optionally use `-tune` to change settings for specific inputs; see the [FFmpeg H.264 wiki](https://trac.ffmpeg.org/wiki/Encode/H.264#FAQ).

| Tuning | Description |
| :--- | :--- |
| **-tune film** | Good for live action content. |
| **-tune animation** | Good for animated content with areas of flat colors. |
| **-tune grain** | Good for live action content where you want to preserve the grain as much as possible. |

See also: [https://superuser.com/questions/564402/explanation-of-x264-tune](https://superuser.com/questions/564402/explanation-of-x264-tune)

### CRF Comparison

To help pick appropriate values with `-crf`, we ran the [Test Framework](enctests/README.html) through some of the [reference media](enctests/sources/enc_sources/README.html).

| ![](enctests/reference-results/h264-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/h264-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/h264-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |

### libx264 preset comparisons

Below is a comparison of preset values at `-crf 18`, 10-bit 4:2:0, with the example command's settings, on three
10-bit DPX Chimera clips and a 16-bit Sparks sequence (200 frames each, FFmpeg 9.0.2).
You can encode with `-preset medium` or `-preset slow`; slower presets gain nothing at the same CRF. Fast, medium, slow
and slower are within about 0.2 dB PSNR Y' of each other, and veryfast is 0.7 to 1.4 dB lower. `veryslow` and
`placebo` make files 5-15% smaller but with 0.3 to 0.5 dB lower PSNR, at about 5-7 and 20-30 times the encoding time
of `medium`.

| ![](enctests/reference-results/h264-test-encode_time.png)  Preset values against encoding time. |
| ![](enctests/reference-results/h264-test-filesize.png) Preset values against file size, which varies by up to about 20% between presets. |
| ![](enctests/reference-results/h264-test-psnr_y_harmonic_mean.png) Preset values against PSNR Y' harmonic mean (quality). VMAF is not shown: it was 99.75 to 99.98 for every preset, too close to 100 to tell them apart. |

### H.264 Bitdepth

Always set `-pix_fmt`. Without it, FFmpeg picks the format closest to the input: from RGB images that is `yuv444p` (or `yuv444p10le` from 16-bit images), High 4:4:4 Predictive, which many players can't play. `yuv420p` (8-bit 4:2:0) is the most widely supported format. We recommend 10-bit 4:2:0 (`-pix_fmt yuv420p10le`) where your players allow it, since it avoids most of the banding of 8-bit at a similar file size.

In our tests on macOS 26, Safari, Chrome and Firefox all played 10-bit H.264, although Chrome placed its chroma half a pixel off (see [Chroma Siting Check](sourceimages/chroma_siting_check/README.html#players)). In November and December 2026, 10-bit 4:2:0 also played in Chrome and Edge on Windows and in Firefox on Linux (with FFmpeg installed); on one Linux machine, Chrome gave no frame for it. On an iPad, Safari and Chrome played it too, and Edge on macOS. Firefox on Windows did not play it (decode error). Android and hardware players have not been tested. Where a file has to play everywhere, use `-pix_fmt yuv420p`.

Other formats are selected with `-pix_fmt`, which usually selects the appropriate H.264 profile automatically. Set `-profile:v` explicitly for compatibility with specific hardware decoders.

| Pixel Format | Recommended Profile | Supported Features |
| :--- | :--- | :--- |
| **yuv420p10le** | `high10` | 10-bit color, 4:2:0 subsampling. |
| **yuv422p10le** | `high422` | 10-bit color, 4:2:2 subsampling. |
| **yuv444p10le** | `high444` | 10-bit color, 4:4:4 subsampling. |

### Hardware Acceleration

#### macOS VideoToolbox

Uses the Apple hardware encoder; suited to fast proxies and web review on Apple Silicon. Without the `zscale` and
`setparams` filters, an RGB source is converted with libswscale and the output is untagged (tested on FFmpeg 6.1.6
and 9.1).

```console
ffmpeg -i input.mov \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
    -c:v h264_videotoolbox -profile:v high -pix_fmt yuv420p -b:v 10M output.mp4
```

#### NVIDIA NVENC

Uses NVIDIA's dedicated hardware encoder (available on Windows/Linux).

```console
ffmpeg -i input.mov \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
    -c:v h264_nvenc -preset slow -rc vbr -cq 19 -pix_fmt yuv420p output.mp4
```

This command has not been tested here (no NVIDIA GPU).

### Lossless Encoding

For lossless encoding with `libx264`, use `-qp 0`. `-crf 0` is not lossless at 10-bit: on the chip chart it gave errors of up to 11 code values at `yuv420p10le` and 22 at `yuv444p10le`, where `-qp 0` was exact (FFmpeg 6.1.6, 9.0.2 and 9.1). At 8-bit, `-crf 0` was exact too. Only the encode is lossless; the RGB to Y'CbCr conversion before it still rounds. Lossless files can be extremely large and may not play back in standard web browsers.

```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
    -c:v libx264 -qp 0 -pix_fmt yuv444p10le -color_range tv -colorspace bt709 output_lossless.mp4
```
