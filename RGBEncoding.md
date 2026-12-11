---
layout: default
nav_order: 3.8
title: RGB Encoding
description: "Encoding RGB without converting to Y'CbCr: which codecs, encoders and bit depths support it, and which browsers show the right colors."
parent: Encoding Overview
---

# RGB Encoding <a name="rgbencode"></a>

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

You do not *have* to encode into Y'CbCr: a number of codecs support RGB directly. It removes any concern that the Y'CbCr conversion affects the imagery, at a cost in file size: in the graphs below (FFmpeg 7.0, CRF 18), `libx264rgb` files were 3 to 7 times the size of `libx264` 4:4:4 Y'CbCr, with a slightly higher VMAF.

| Codec Family | FFmpeg encoder | Bit depth | `pix_fmt` | Web Support |
| ------------ | ------------ | ------------ | ------------ | ------------ |
| [H.264](Encodeh264.html) | `libx264rgb` | 8 | rgb | Chrome, Edge, Firefox on Linux; Safari with wrong colors; fails in Firefox on macOS and Windows |
| [HEVC/H.265](EncodeHevc.html) | `libx265` | 8 10 12 | rgb rgb-10 rgb-12 | Right colors only in Chrome and Edge on macOS, and Firefox on Linux (not 12-bit) |
| [VP9](EncodeVP9.html) | `libvpx-vp9` | 8 10 12 | rgb rgb-10 rgb-12 | Chrome, Edge, Firefox (not 12-bit); not Safari |
| [AV1](EncodeAv1.html) | `libaom-av1` | 8 10 12 | rgb rgb-10 rgb-12 | Chrome, Edge, Firefox (wrong colors at 12-bit); not Safari |
| [MJPEG](EncodeMJPEG.html) | `mjpeg` | 8 | yuv-4:2:0 yuv-4:2:2 yuv-4:4:4 (no RGB, see below) | no |
| [DNxHR 444](EncodeDNXHD.html) | `dnxhd -profile:v dnxhr_444` | 10 | `gbrp10le` (near-lossless, not lossless) | no |
| [HTJ2K](EncodeHTJ2K.html) | none in FFmpeg (OpenJPH or Kakadu, or `oiiotool`) | 8 -> 16 | rgb | no |

The web column comes from our [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html) (November and December 2026: Chrome 157-158, Edge 158, Firefox 140-161, Safari 26.6.2 on macOS and 27.2 on iOS). `libx264rgb`, `libx265`, `libvpx-vp9` and `libaom-av1` accept `gbrp`-style formats on FFmpeg 6.1.6 to 9.1; `libsvtav1` has no RGB mode. `hevc_videotoolbox` accepts `bgra` but encodes Y'CbCr 4:2:0, so it cannot store RGB. HEVC RGB plays but with wrong colors in Firefox on macOS and in Safari, with reduced chroma in Chrome on Windows, and not at all in Edge on Windows or Chrome on Linux; Firefox on Windows played only 10-bit, with wrong colors. AV1 RGB (`libaom-av1`) played in Chrome, Edge and Firefox, with wrong colors at 12-bit in Firefox.

## H.264 RGB Encoding

FFmpeg offers x264's RGB encoding through the separate `libx264rgb` encoder (`bgr0`, `bgr24` or `rgb24` in, stored
as `gbrp`):

```console
-c:v libx264rgb
```

Chrome and Edge play it, as does Firefox on Linux; Safari plays it with wrong colors and Firefox on macOS and Windows fails to decode it (see the table above). `-c:v libx264` has no RGB
pixel formats: asking it for `-pix_fmt rgb24` or `-pix_fmt gbrp` does not fail: it logs "Incompatible pixel format ... auto-selecting format 'yuv444p'" and writes Y'CbCr 4:4:4 instead. If you also pass `-colorspace rgb`, those Y'CbCr samples are labelled as RGB (matrix 0), and FFmpeg decodes them with badly wrong colors (mean error around 60 code values at 8-bit, on every version from 6.0 to 9.1). Use `libx264rgb`.
Tested on FFmpeg 6.1.6, 7.1.5, 8.1, 9.0.2 and 9.1.

## mjpeg RGB Encoding

FFmpeg's `mjpeg` encoder cannot store RGB. Asking for `-pix_fmt rgb24` gives a file in full-range BT.601
Y'CbCr 4:4:4 (`yuvj444p`), which FFmpeg's decoder converts back to RGB correctly. Do not set `-colorspace rgb`:
the MOV/MP4 `colr` atom then says matrix 0 (RGB) on 6.1.6 and 7.0, and on 8.1 and later frames tagged `gbr` make
ffprobe report the file as RGB, so players that trust the tag decode it wrongly. It is not an RGB encode, and it is
8-bit only. For details see [MJPEG](EncodeMJPEG.html).

## VP9 RGB Encoding

VP9 has some excellent 10-bit and 12-bit RGB encodes.

Example encoding:

<!---
name: test_vp9_rgb
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the result of this command on both charts (p99 1/2, mean 0.025/0.134;
     # identical on 6.1.6, 7.1.5 and 9.1, 2026-12-10). With scale instead of zscale the chip chart's mean is 0.214,
     # so mean < 0.2 fails it; RGB to RGB has no matrix, so the difference is small.
   - testtype: assertresults
     tests:
     - assert: stringmatch
       value: color_space
       string: gbr
     - assert: stringmatch
       value: colr
       string: nclx 1/1/0 pc
     - assert: less
       value: p99_error_10bit
       less: 2.5
     - assert: less
       value: mean_error_10bit
       less: 0.2
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: bt709
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v libvpx-vp9 \
    -crf 22 -pix_fmt gbrp10le -quality good -row-mt 1 -speed 2 \
    -vf "zscale=range=full,format=gbrp10le,setparams=color_primaries=bt709:color_trc=bt709" \
    -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb   \
     -y outputfile.mp4
```

## RGB Comparisons

These are the settings behind the graphs below (FFmpeg 7.0, April 2024), kept as a record. Do not copy them: the
`8bit_mjpeg` wedge is Y'CbCr, not RGB, and is labelled as RGB (see [above](#mjpeg-rgb-encoding)), and from
FFmpeg 7.1 `-color_primaries` and `-color_trc` are ignored, so the files have no primaries or transfer (measured with
the same flags and filter on `libx265` `gbrp10le`: tagged on 6.1.6 and 7.0, untagged on 7.1.5, 8.1, 9.0.2 and 9.1).
Set them with `setparams`, as in the [VP9 example](#vp9-rgb-encoding).

| *label* | *Codec Params* |
| --- | --- |
| 8bit_h264 | (Y'CbCr baseline) -c:v libx264 -pix_fmt yuv444p -preset slow -crf 18 -vf "scale=in_range=full:in_color_matrix=bt709:out_range=tv:out_color_matrix=bt709" -color_primaries bt709 -color_range tv -color_trc bt709 |
| 10bit_h264 | (Y'CbCr baseline) -c:v libx264 -pix_fmt yuv444p10le -preset slow -crf 18 -vf "scale=in_range=full:in_color_matrix=bt709:out_range=tv:out_color_matrix=bt709" -color_primaries bt709 -color_trc bt709 -colorspace bt709 |
| 8bit_libx264rgb | -c:v libx264rgb -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb -crf 18 -pix_fmt rgb24 -preset slow -vf "scale=in_range=full:out_range=full" -x264-params keyint=15:no-deblock=1 |
| 8bit_mjpeg | -c:v mjpeg -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb -pix_fmt rgb24 -q:v 2 -vf "scale=in_range=full:out_range=full" |
| vp9_10bit_rgb | -c:v libvpx-vp9 -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb -crf 22 -pix_fmt gbrp10le -quality good -row-mt 1 -speed 2 -vf "scale=in_range=full:out_range=full" |
| vp9_12bit_rgb | -c:v libvpx-vp9 -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb -crf 22 -pix_fmt gbrp12le -quality good -row-mt 1 -speed 2 -vf "scale=in_range=full:out_range=full" |
| vp9_8bit_rgb | -c:v libvpx-vp9 -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb -crf 22 -pix_fmt gbrp -quality good -vf "scale=in_range=full:out_range=full" |

| ![](enctests/reference-results/rgb-tests-filesize.png) |
| File size for the different RGB encodes. |
| ![](enctests/reference-results/rgb-tests-encode_time.png) |
| Encoding time for the different RGB encodes. |
| ![](enctests/reference-results/rgb-tests-vmaf_harmonic_mean.png) |
| Mean VMAF for the different RGB encodes. |

For more details see:

* [Comparing full-range vs. limited (TV) range vs. dithering](tests/greyramp-fulltv/compare.html)
* [TV vs. full range](ColorPreservation.html#tvfull)
