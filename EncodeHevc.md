---
layout: default
nav_order: 4.2
title: HEVC/H.265 Encoding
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

H.265 (High Efficiency Video Coding - HEVC) is one of the replacements for H.264. It allows for a reduction of file size compared to H.264 of 25-50% and supports frame formats up to 8K (UHDTV). It also has support for HDR, which we go into more [here](enctests/HDR_Encoding.html).

In our tests on macOS, Safari, Chrome and Firefox all played HEVC. Browsers generally rely on the operating system or GPU to decode it, so support varies from machine to machine; see the note under [Codecs reviewed](Encoding.html#encode).

See [FFmpeg H.265 docs](https://trac.ffmpeg.org/wiki/Encode/H.265)

There are four HEVC encoders available to FFmpeg:

* [libx265](#libx265)
* [hevc_videotoolbox](#hevc_videotoolbox) - Available on MacOS via the videotoolbox library.
* [hevc_nvenc](#hevc_nvenc) - NVIDIA GPU encoder.
* hevc_qsv - Intel Quick Sync Video Acceleration.

## libx265

Supported pixel formats (FFmpeg 9.0):
yuv420p yuvj420p yuv422p yuvj422p yuv444p yuvj444p gbrp yuv420p10le yuv422p10le yuv444p10le gbrp10le yuv420p12le yuv422p12le yuv444p12le gbrp12le gray gray10le gray12le

Example encoding:

<!---
name: test_h265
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
       less: 8
     - assert: less
       value: mean_error_10bit
       less: 1.25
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
    -movflags +faststart -y outputfile.mp4
```

| Flag | Description |
| -- | -- |
| -preset slow | Can be one of ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow and placebo |
| -crf 22 | Similar to H.264, default is 28 which is on the low quality side |
| -x265-params lossless=1 | Does lossless encoding, -crf 0 is not required |
| -tag:v hvc1 | Tag the file as `hvc1`, which Apple players (QuickTime Player, Safari) need to play HEVC in MP4/MOV |
| -profile:v main | Profile can be one of main or main10 or main12 |
| **-movflags +faststart** | `faststart` re-organizes the mp4 file, so that it doesn't have to read the whole file to start playback, useful for streaming. It can add a second or so to do this, since it does require re-writing the file. |
| **-vf "zscale=...,setparams=..."** | Convert the RGB images to BT.709 Y'CbCr with zscale and tag the result; see [FFmpeg zscale Filter](EncodeZscale.html). The `-color_*` flags are then not needed, but are harmless. |

## libx265 crf values

To help pick appropriate values with the CRF flag, we have run the [Test Framework](enctests/README.html) through some of the [reference media](enctests/sources/enc_sources/README.html).

If you are trying to map crf values from H.264, [VS_Fan](http://forum.doom9.net/showthread.php?p=1940750) came up with the following remapping formula:

```console
x265_crf(x264_crf) = 1.09 * x264_crf −  4.19
```

| ![](enctests/reference-results/hevc-crf-test-encode_time.png)  This is showing CRF values against encoding time. |
| ![](enctests/reference-results/hevc-crf-test-filesize.png) This is showing CRF values against file size. |
| ![](enctests/reference-results/hevc-crf-test-vmaf_harmonic_mean.png) This is showing CRF values against VMAF harmonic mean |

## libx265 preset comparisons

Below is showing a comparison of different preset values with a crf value of 18.
It shows that you really can just encode with -preset medium or -preset slow anything higher is really not gaining you anything.

| ![](enctests/reference-results/hevc-test-encode_time.png)  This is showing preset values against encoding time. |
| ![](enctests/reference-results/hevc-test-filesize.png) This is showing preset values against file size. |
| ![](enctests/reference-results/hevc-test-vmaf_harmonic_mean.png) This is showing preset values against VMAF harmonic mean |

## hevc_videotoolbox

Supported pixel formats (FFmpeg 9.0):
nv12 yuv420p bgra ayuv p010le p210le

## hevc_nvenc

Supported pixel formats:
yuv420p nv12 p010le yuv444p p016le yuv444p16le bgr0 bgra rgb0 rgba x2rgb10le x2bgr10le gbrp gbrp16le cuda d3d11

<https://gist.github.com/jbboehr/f487b659cac086b176703c718d797f3b>
<https://superuser.com/questions/1296374/best-settings-for-ffmpeg-with-nvenc>
