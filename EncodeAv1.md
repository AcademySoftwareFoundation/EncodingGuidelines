---
layout: default
nav_order: 4.5
title: AV1 Encoding
description: "AV1 encoding with libsvtav1, libaom-av1, librav1e and NVIDIA NVENC (av1_nvenc) in FFmpeg: recommended commands, with CRF, quality and speed comparisons."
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

FFmpeg has three software AV1 encoders, and a hardware encoder for NVIDIA GPUs:

* [`libsvtav1`](#libsvtav1)
* [`libaom-av1`](#libaom-av1)
* [`librav1e`](#librav1e)
* [`av1_nvenc`](#av1_nvenc) - NVIDIA GPU encoder.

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

## av1_nvenc

The NVIDIA hardware encoder (NVENC). It needs a GPU with an AV1 encoder, which means a GeForce RTX 40 series or later. We tested it on an RTX 5070 Ti with FFmpeg 9.1 on Windows.

Supported pixel formats: `yuv420p` `nv12` (8-bit) and `yuv420p10le` `p010le` (10-bit). All of these are 4:2:0.

FFmpeg lists 4:2:2 and 4:4:4 formats (`yuv422p10le`, `yuv444p`, `p210le`, `yuv444p16le` and others) in `ffmpeg -h encoder=av1_nvenc`, but on the RTX 5070 Ti every one of them failed with "Invalid argument", with or without `-profile:v high` or `professional`. `p012le` and `p016le` are accepted but encode as 10-bit, so you do not get a 12-bit file. If you need 4:2:2, 4:4:4 or 12-bit AV1, use [`libaom-av1`](#libaom-av1).

Example encoding:

```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v av1_nvenc \
        -pix_fmt yuv420p10le -rc vbr -b:v 0 -cq 25 -preset p5 -tune hq \
        -vf "scale=in_range=full:in_color_matrix=bt709:out_range=tv:out_color_matrix=bt709" \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mp4
```

This command is not run by the documentation tests, because they need an NVIDIA GPU, and we have not run the [YCbCr conversion checks](Encoding.html) on `av1_nvenc`. The comparison below used the same `scale` filter with numeric colour tags.

| Flag | Description |
| --- | --- |
| **-rc vbr -b:v 0** | Together with `-cq`, this gives constant quality rather than a target bitrate. |
| **-cq 25** | The quality level. In FFmpeg 9.1 it accepts 0 to 63 (0 means automatic); lower is better quality and a larger file. This is not the same scale as the `-crf` of `libaom-av1` or `libsvtav1`, so compare at equal VMAF, PSNR or file size, not at equal numbers. |
| **-preset p5** | `p1` (fastest) to `p7` (slowest, best compression). The default is `p4`. |
| **-tune hq** | High quality tuning (the default in FFmpeg 9.1). |

### CQ and preset comparison for av1_nvenc

We ran the [Test Framework](enctests/README.html) on `chimera_coaster` (200 frames, 1080p, 10-bit 4:2:0, FFmpeg 9.1, RTX 5070 Ti), with [nvencav1_cq_tests.yml](enctests/test_wedge_configs/nvencav1_cq_tests.yml). File size is in MB for the 200 frames, and PSNR is the Y harmonic mean in dB.

| `-cq` | Preset | File size | VMAF | PSNR Y |
| --- | --- | --- | --- | --- |
| 16 | p1 | 17.8 | 99.99 | 50.95 |
| 16 | p7 | 17.1 | 99.99 | 51.15 |
| 20 | p1 | 12.8 | 99.98 | 49.76 |
| 20 | p7 | 12.2 | 99.98 | 50.01 |
| 25 | p1 | 7.8 | 99.97 | 47.80 |
| 25 | p7 | 7.5 | 99.97 | 48.13 |
| 30 | p1 | 4.9 | 99.92 | 45.85 |
| 30 | p7 | 4.7 | 99.91 | 46.19 |

(p3 and p5 fall between p1 and p7 at every `-cq`.)

* The preset makes little difference to quality: from `p1` to `p7` the files were about 4% smaller and PSNR about 0.2 to 0.3 dB higher. `-cq` is what changes the file size, by about 3.6 times from 16 to 30.
* VMAF stays above 99.9 for every setting, so on this clip it cannot tell them apart. Use PSNR and file size.
* Every encode took 0.9 to 1.0 seconds for the 200 frames (the whole `ffmpeg` command, including reading the PNG files), whatever the preset. That is probably limited by reading the input, not by the encoder. For scale, `libsvtav1 -preset 5` took 4 to 5 seconds and `libaom-av1 -cpu-used 5` about 3 minutes for the same clip (see above; those runs used different CRF scales, and `libaom-av1` was 4:2:2).

We have not yet compared `av1_nvenc` against `libaom-av1` and `libsvtav1` at equal quality, 4:2:0 10-bit.
