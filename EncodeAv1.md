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

AV1 is an open-source, royalty-free codec developed by the [Alliance for Open Media](https://en.wikipedia.org/wiki/Alliance_for_Open_Media) (AOMedia), a non-profit industry consortium. It is reported to be up to 50% more efficient than H.264; in our codec comparison (FFmpeg 9.0.2), `libsvtav1` 10-bit files were 10 to 30% smaller than `libx264` 10-bit at the same or higher VMAF (see [Codec Comparisons](Encoding.html)).

Being open-source and royalty-free makes AV1 attractive to the VFX community, but `libaom-av1` and `librav1e` are much slower than H.264, which may hinder adoption. `libsvtav1` at preset 5 was about as fast as `libx264 -preset slow` in our codec comparison (FFmpeg 9.0.2).

For general FFmpeg information on AV1, see the [FFmpeg AV1 wiki](https://trac.ffmpeg.org/wiki/Encode/AV1).

AV1 has browser support in Chrome, Edge, Firefox and (on some devices) Safari.

In our tests (November and December 2026, see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)), Chrome, Edge and Firefox on desktop played every AV1 movie (4:2:0, 4:2:2, 4:4:4 and RGB at 8, 10 and 12-bit), except that Firefox showed 12-bit RGB with wrong colors and Chrome on Linux failed on the `libsvtav1` 4:2:0 movies (wrong colors at 8-bit, no frame at 10-bit). Opera was not tested.

Safari plays AV1 only on Apple devices that have an AV1 hardware decoder; on older hardware it does not play. Safari 26.6.2 on the Mac we tested played none of the movies. On an iPad, Safari and Chrome played AV1 4:2:0 at 10-bit, and at 8-bit with wrong colors, but not 4:2:2, 4:4:4, RGB or 12-bit.

Outside the web browser, support is growing but uneven; FFmpeg-based players and VLC play it, and support in other applications varies by version and hardware (not tested here).

AV1 is supported in the MP4 and WebM containers, but not in MOV.

FFmpeg has three AV1 encoders:

* [`libsvtav1`](#libsvtav1)
* [`libaom-av1`](#libaom-av1)
* [`librav1e`](#librav1e)

## Libsvtav1

[SVT-AV1](https://gitlab.com/AOMediaCodec/SVT-AV1) was originally developed by Intel and Netflix. In 2020 it was adopted by AOMedia's Software Implementation Working Group as the basis of future AV1 development.
It supports fewer pixel formats than `libaom-av1`.

Supported pixel formats: `yuv420p` `yuv420p10le`

Example encoding:

<!---
name: test_libsvtav1
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command (chip chart p99 2-3, mean 0.17-0.27;
     # bars p99 1, mean 0.02; 6.1.6 to 9.1, 2026-12-11). The same command with scale (white +3.48 chip chart, +2.99
     # bars, mean 0.82), or with no filter, fails.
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
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libsvtav1 \
        -pix_fmt yuv420p10le -crf 18 -preset 5  -svtav1-params tune=0 \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mp4
```

| Flag | Description |
| --- | --- |
| **-crf 18** | This is the constant rate factor, which controls quality over a range of 0-63. The default is 35 (SVT-AV1 2.1 and 3.1, FFmpeg 6.1 to 9.1), which is a little low in quality. Values closer to 18 are recommended, at the expense of file size. For more on this see the [CRF comparison](#crf-comparison-for-libsvtav1) below. |
| **-preset 5** | Trades encoding speed against compression efficiency. The range is 0-13 with SVT-AV1 2.x; from SVT-AV1 3.x, presets above 10 run as 10 (measured with SVT-AV1 3.1.2, which logs "Preset M13 is mapped to M10"). See below for comparisons. |

### CRF Comparison for libsvtav1

To help pick appropriate values with the CRF flag, we ran the [Test Framework](enctests/README.html) on some of the [reference media](enctests/sources/enc_sources/README.html), at `-preset 5` (10-bit 4:2:0, FFmpeg 9.0.2 with SVT-AV1 3.1.2).

| ![](enctests/reference-results/av1-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/av1-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/av1-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |
| ![](enctests/reference-results/av1-crf-test-psnr_y_harmonic_mean.png) CRF values against PSNR Y harmonic mean. |

### Preset values for libsvtav1

| ![](enctests/reference-results/av1-preset-test-encode_time.png)  Preset values against encoding time. |
| ![](enctests/reference-results/av1-preset-test-filesize.png) Preset values against file size. |
| ![](enctests/reference-results/av1-preset-test-vmaf_harmonic_mean.png) Preset values against VMAF harmonic mean. |
| ![](enctests/reference-results/av1-preset-test-psnr_y_harmonic_mean.png) Preset values against PSNR harmonic mean. |

These graphs use a CRF of 15 on four different media clips. The preset mostly affects the encoding time and the file size. VMAF stays above 99.9 for every preset, but PSNR does fall: preset 10 is 1.2 to 3.9 dB below preset 1, and its files are 20 to 72% larger. Preset 5 is a good compromise: it was 12 to 18 times faster than preset 1, for 0.4 to 1.2 dB less PSNR and files 12 to 51% larger. Files grow by another 15 to 25% from preset 5 to 6.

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

<!---
name: test_libaomav1
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command (chip chart p99 2-4, mean
     # 0.14-0.57; bars p99 1-2, mean 0.01-0.05; 6.1.6 and 9.1, 2026-12-11). The scale version fails white_error.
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
       less: 0.7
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
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libaom-av1  \
        -pix_fmt yuv420p10le -cpu-used 6 -crf 20 -row-mt 1 \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mp4
```

| Flag | Description |
| --- | --- |
| `-cpu-used 6` | This sets how efficient the compression will be. The default is 1. Raising it increases encoding speed at some cost to quality and rate control accuracy. In the default `good` usage, values above 6 give the same result as 6; `-usage realtime` and `-usage allintra` accept higher values (FFmpeg allows up to 8). See below for comparison. |
| `-row-mt 1` | Row-based multithreading (see [here](https://trac.ffmpeg.org/wiki/Encode/VP9#rowmt)). libaom turns it on by default, so this only makes it explicit; `-row-mt 0` gives a different file and is 2 to 3 times slower (FFmpeg 6.1.6 and 9.1). |
| `-usage allintra` | Encodes every frame as an intra frame. It needs a `-crf`. |
| `-arnr-strength` | Sets the strength of the alt-ref temporal filter (noise reduction), 0 to 6, default 5. Lower values, e.g. 1, keep more grain and noise. |
| `-aom-params tune-content=film` | Turns on film-grain synthesis, which adds synthetic grain to the picture; not recommended for review. |

`libaom-av1` smooths noise (probably through its alt-ref temporal filter, see `-arnr-strength`), which suits animated media but can be a problem for live action, particularly noisy content such as water or particles. Lower the CRF or `-arnr-strength` to counter this; a lower CRF mainly costs file size (CRF 30 to 16 made the file about 2.4 times larger and the encode about 15% slower at `-cpu-used 5`, FFmpeg 9.0.2).

### cpu-speed Comparison for libaom-av1

To help pick appropriate values with the `-cpu-used` flag, we ran the [Test Framework](enctests/README.html) on one of the test media (`chimera_coaster`, 200 frames, 10-bit 4:2:2, FFmpeg 9.0.2 with libaom 3.6.1). The results are below. `-cpu-used 1` and `2` are not shown: every one of those encodes took longer than the framework's 30-minute limit.

| ![](enctests/reference-results/aomav1-crf-test-encode_time.png)  | ![](enctests/reference-results/aomav1-crf-test-encode_time_zoom.png) |
| `-cpu-used` values against encoding time (seconds). `-cpu-used 3` takes 13 to 16 minutes, and `-cpu-used 6` about 2 minutes. | Same graph on a 0-500 scale. `-cpu-used 5` took about 3 minutes; `libsvtav1` at `-preset 5` took 4 to 5 seconds for the same clip and CRF values, at 4:2:0 rather than 4:2:2, so `libaom-av1` is roughly 35 to 40 times slower. |

| ![](enctests/reference-results/aomav1-crf-test-filesize.png) `-cpu-used` values against file size. |
| ![](enctests/reference-results/aomav1-crf-test-vmaf_harmonic_mean.png) `-cpu-used` values against VMAF harmonic mean. |
| ![](enctests/reference-results/aomav1-crf-test-psnr_y_harmonic_mean.png) `-cpu-used` values against PSNR Y harmonic mean. |

The `-cpu-used` value makes little difference to quality: VMAF varies by less than 0.15 between them at any CRF. Going from `-cpu-used 3` to `6` made the encode 7 to 8.5 times faster, for files 9 to 14% larger and 0.5 to 0.7 dB less PSNR.

See also (these are guides for `aomenc`, the encoder that is part of libaom, but many of the parameters map to FFmpeg):

* [A 2nd generation guide to aomenc-av1](https://forum.doom9.org/showthread.php?t=183906)
* [Making aomenc-AV1/libaom-AV1 the best it can be in a sea of uncertainty](https://old.reddit.com/r/AV1/comments/lfheh9/encoder_tuning_part_2_making_aomencav1libaomav1/)
* [Av1an](https://rust-av.github.io/Av1an/Encoders/aomenc.html)
* [AV1 Codec Wiki](https://wiki.x266.mov/docs/encoders/aomenc)

## librav1e

[librav1e](https://github.com/xiph/rav1e) is the Xiph encoder for AV1, written in Rust.

Supported pixel formats:
`yuv420p` `yuvj420p` `yuv420p10le` `yuv420p12le` `yuv422p` `yuvj422p` `yuv422p10le` `yuv422p12le` `yuv444p` `yuvj444p` `yuv444p10le` `yuv444p12le`

There is no CRF flag, so use `-qp` (0 to 255). We have not tested it with current FFmpeg builds (none of our builds include `librav1e`); in an earlier test (FFmpeg 7.0.1) it was much slower than `libsvtav1`.
