---
layout: default
nav_order: 4.5
title: AV1 Encoding
description: "AV1 encoding with libsvtav1, libaom-av1 and librav1e in FFmpeg: recommended commands, with CRF and speed comparisons."
parent: Codec Comparisons
---

# AV1

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

AV1 is an open-source, royalty-free codec developed by the [Alliance for Open Media](https://en.wikipedia.org/wiki/Alliance_for_Open_Media) (AOMedia), a non-profit industry consortium. It can be up to 50% more efficient than H.264.

Being open-source and royalty-free makes AV1 attractive to the VFX community, but most AV1 encoders are significantly slower than H.264, which may hinder adoption. They are under active development, so this may change.

For general FFmpeg information on AV1, see the [FFmpeg AV1 wiki](https://trac.ffmpeg.org/wiki/Encode/AV1).

AV1 has browser support in:

* Chrome
* Edge
* Firefox
* Opera

In our tests (November and December 2026, see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)), Chrome, Edge and Firefox played every AV1 movie (4:2:0, 4:2:2, 4:4:4 and RGB at 8, 10 and 12-bit), except that Firefox showed 12-bit RGB with wrong colors and one Linux Chrome machine failed on 4:2:0 (wrong colors at 8-bit, no frame at 10-bit). Opera was not retested.

Safari plays AV1 only on Apple devices that have an AV1 hardware decoder; on older hardware it does not play. Safari 26.6.2 on the Mac we tested played none of the movies. On an iPad, Safari and Chrome played AV1 4:2:0 at 8 and 10-bit, but not 4:2:2, 4:4:4, RGB or 12-bit.

Outside of the web browser, AV1 support is largely limited to Houdini, FFmpeg and VLC.

AV1 is supported in the MP4 and WebM containers, but not in MOV.

FFmpeg has three AV1 encoders:

* [`libsvtav1`](#libsvtav1)
* [`libaom-av1`](#libaom-av1)
* [`librav1e`](#librav1e)

## Libsvtav1

[SVT-AV1](https://gitlab.com/AOMediaCodec/SVT-AV1) was originally developed by Intel and Netflix. In 2022 it was adopted by AOMedia as the basis of future development for AV1.
It supports fewer pixel formats than `libaom-av1`.

Supported pixel formats: `yuv420p` `yuv420p10le`

Example encoding:

<!---
name: test_libsvtav1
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
       less: 7
     - assert: less
       value: mean_error_10bit
       less: 1.0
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
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libsvtav1 \
        -pix_fmt yuv420p10le -crf 18 -preset 5  -svtav1-params tune=0 \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mp4
```

| Flag | Description |
| --- | --- |
| **-crf 18** | This is the constant rate factor, which controls quality over a range of 0-63. The default is 35 (SVT-AV1 as built with FFmpeg 6.1 to 9.0), which is a little low in quality. Values closer to 18 are recommended, at the expense of file size. For more on this see the [CRF comparison](#crf-comparison-for-libsvtav1) below. |
| **-preset 5** | Trades encoding speed against compression efficiency. The supported preset range is 0-13. See below for comparisons. |

### CRF Comparison for libsvtav1

To help pick appropriate values with the CRF flag, we ran the [Test Framework](enctests/README.html) on some of the [reference media](enctests/sources/enc_sources/README.html).

| ![](enctests/reference-results/av1-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/av1-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/av1-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |

### Preset values for libsvtav1

| ![](enctests/reference-results/av1-preset-test-encode_time.png)  Preset values against encoding time. |
| ![](enctests/reference-results/av1-preset-test-filesize.png) Preset values against file size. |
| ![](enctests/reference-results/av1-preset-test-vmaf_harmonic_mean.png) Preset values against VMAF harmonic mean. |
| ![](enctests/reference-results/av1-preset-test-psnr_y_harmonic_mean.png) Preset values against PSNR harmonic mean. |

These graphs use a CRF of 15 on four different media clips. They show that the preset affects the amount of compression and the encoding time, but not the quality of the result (at least up to preset 9).

See also:

* [SVT-AV1 with FFmpeg](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/Ffmpeg.md)
* [SVT-AV1 arguments](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/Parameters.md)
* [SVT-AV1 Common Questions](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/CommonQuestions.md)
* [SVT-AV1 encoder user guide](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/svt-av1_encoder_user_guide.md)

## libaom-av1

This is the reference AV1 encoder from the [Alliance for Open Media](https://github.com/AOMediaCodec/community/wiki).

Supported pixel formats:
`yuv420p` `yuv422p` `yuv444p` `gbrp` `yuv420p10le` `yuv422p10le` `yuv444p10le` `yuv420p12le` `yuv422p12le` `yuv444p12le` `gbrp10le` `gbrp12le` `gray` `gray10le` `gray12le`

Example encoding:

```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libaom-av1  \
        -pix_fmt yuv420p10le -cpu-used 6 -crf 20 -row-mt 1 \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mp4
```

| Flag | Description |
| --- | --- |
| `-cpu-used 6` | This sets how efficient the compression will be. The default is 1. Raising it increases encoding speed at some cost to quality and rate control accuracy. Values above 6 are reset to 6 unless real-time encoding is enabled. See below for comparison. |
| `-row-mt 1` | This enables row-based multithreading (see [here](https://trac.ffmpeg.org/wiki/Encode/VP9#rowmt)) which is not enabled by default. |
| `-usage allintra` | Encodes every frame as an intra frame. |
| `-arnr-strength` | This decreases the amount of noise reduction you get; setting it to 1 helps preserve grain and some noisy pictures. |
| `-aom-params tune-content=film` | There is a tune parameter, but it seems to make the picture grainy and is not recommended. |

`libaom-av1` has an aggressive denoiser, which suits animated media but can be a problem for live action, particularly noisy content such as water or particles. Lower the CRF to counter this, at some cost in encoding speed.

### cpu-speed Comparison for libaom-av1

To help pick appropriate values with the `-cpu-used` flag, we ran the [Test Framework](enctests/README.html) on one of the test media. The results are below.

| ![](enctests/reference-results/aomav1-crf-test-encode_time.png)  | ![](enctests/reference-results/aomav1-crf-test-encode_time_zoom.png) |
| This shows `-cpu-used` values against encoding time. Values of 1 and 2 take more than 15 minutes, where most other encoders are closer to 30 seconds. | Same graph of `-cpu-used` value against encoding time, on a 0-500 scale. This shows `-cpu-used 5` is now only twice as slow as `libsvtav1`, but at 4:2:2 vs. 4:2:0. |

| ![](enctests/reference-results/aomav1-crf-test-filesize.png) `-cpu-used` values against file size. |
| ![](enctests/reference-results/aomav1-crf-test-vmaf_harmonic_mean.png) `-cpu-used` values against VMAF harmonic mean. |

See also (these are guides for `aomenc`, the encoder that is part of libaom, but many of the parameters map to FFmpeg):

* [A 2nd generation guide to aomenc-av1](https://forum.doom9.org/showthread.php?t=183906)
* [Making aomenc-AV1/libaom-AV1 the best it can be in a sea of uncertainty](https://old.reddit.com/r/AV1/comments/lfheh9/encoder_tuning_part_2_making_aomencav1libaomav1/)
* [Av1an](https://rust-av.github.io/Av1an/Encoders/aomenc.html)
* [AV1 Codec Wiki](https://wiki.x266.mov/docs/encoders/aomenc)

## librav1e

[librav1e](https://github.com/xiph/rav1e) is the Xiph encoder for AV1, written in Rust.

Supported pixel formats:
`yuv420p` `yuvj420p` `yuv420p10le` `yuv420p12le` `yuv422p` `yuvj422p` `yuv422p10le` `yuv422p12le` `yuv444p` `yuvj444p` `yuv444p10le` `yuv444p12le`

There is no CRF flag, so use `-qp`; the recommended starting point is about 100. We have not been able to get a substantial speed improvement over `libaom-av1`.
