---
layout: default
nav_order: 4.8
title: MJPEG Encoding
description: "Motion JPEG encoding in FFmpeg: recommended flags, quality settings and chroma siting, and why other codecs are usually a better choice."
parent: Codec Comparisons
---

# MJPEG - Motion JPEG

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

[Motion JPEG](https://en.wikipedia.org/wiki/Motion_JPEG) has historically been common in the VFX industry and is part of the default QuickTime codecs, so is well supported by players, although not typically in web browsers.

MJPEG compresses quickly and holds its quality fairly well, but we recommend higher bit-depth codecs such as VP9, H.264 or HEVC/H.265 (or even ProRes or DNxHD), which also compress better.

## MJPEG

MJPEG has a limited range of pixel formats:
`yuvj420p`, `yuvj422p`, `yuvj444p`, `yuv420p`, `yuv422p`, `yuv444p`

Example encoding:

<!---
name: test_mjpeg
sources: 
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt470bg
     range: pc
     # MJPEG is full range BT.601 by default.
     # Limits (10-bit code values): just above the result of this command, FFmpeg 6.0 and 9.0, 2026-10-26.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-2.5, 2.5]
     - assert: less
       value: p99_error_10bit
       less: 6
     - assert: less
       value: mean_error_10bit
       less: 2.5
     - assert: less
       value: max_error_10bit
       less: 16
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: iec61966-2-1
     - assert: stringmatch
       value: colr
       string: nclc 1/13/5
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 \
   -vf "setparams=color_primaries=bt709:color_trc=iec61966-2-1" -colorspace bt470bg \
   -c:v mjpeg -qscale:v 2 outputfile.mov
```

`setparams` sets the primaries and transfer function, and `-colorspace bt470bg` states the BT.601 matrix that MJPEG
uses anyway; it does not change the pixels. Both are needed for the MOV to get a `colr` atom: without `-colorspace`
the muxer leaves out the primaries and transfer as well, and without `setparams` the file has neither (tested on
6.1.6, 7.1.5 and 9.0.2). The JPEG data itself always says full range BT.601.

Leave `-pix_fmt` off, as above, or use a `yuvj` format such as `-pix_fmt yuvj444p`. Both give correct full-range
files on 6.1.6, 7.0, 7.1.5, 8.1, 9.0.2 and 9.1. On 7.0 and earlier, a plain `-pix_fmt yuv444p` does not encode, and adding `-color_range pc` to make it
encode writes limited-range pixels into a file tagged full range. From 7.1 the conversion is correct.

### Chroma siting {#chroma-siting}

JFIF defines JPEG 4:2:0 and 4:2:2 chroma as centered between the luma samples, and the JPEG data has no field to say
otherwise, so decoders assume it; FFmpeg's decoder always does. (Exif has a `YCbCrPositioning` tag that can say
co-sited, and some cameras set it, but FFmpeg ignores it.) That is the opposite of most other formats (see
[Chroma Siting](ChromaSiting.html)), and of `zscale`'s default, which co-sites the chroma horizontally. For `yuvj420p` or `yuvj422p`, ask `zscale` for centered chroma with `chromal=center`:

<!---
name: test_mjpeg_422_siting
sources:
- sourceimages/chroma_siting_chart.png.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt470bg
     range: pc
   - testtype: assertresults
     tests:
     # Without chromal=center, zscale co-sites the chroma (left) and this fails; scale and no filter give center.
     - assert: stringmatch
       value: chroma_siting_measured
       string: center
     - assert: stringmatch
       value: pixels_match
       string: bt470bg pc
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: colr
       string: nclc 1/13/5
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 \
   -vf "zscale=matrix=470bg:range=full:chromal=center,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
   -pix_fmt yuvj422p -colorspace bt470bg -c:v mjpeg -qscale:v 2 outputfile.mov
```

At its default, `zscale` co-sites the chroma, which a JPEG decoder then shows half a pixel off. `scale`, and no
filter at all, center it, which is right for JPEG. From a JPEG sequence, `chromal=center` is not needed: FFmpeg's
JPEG decoder marks the chroma as centered and `zscale` keeps it (see
[Chroma location](EncodeZscale.html#chroma-location)). The first example, with no `-pix_fmt`, gives 4:4:4, which
has no siting to get wrong. Measured on FFmpeg 6.1.6 to 9.1 (`chroma_siting_tests.yml`); the command above was tested on
6.1.6, 8.1 and 9.1.

## Recommended Flags

| Flag | Description |
| --- | --- |
| `-qscale:v 2` | The compression factor, from 2 to 31, where 2 is the best quality. See the [alternative approach](#alternative-approach) for higher quality. |

### qscale:v Comparison

Below is a comparison of different `-qscale:v` values.

| ![](enctests/reference-results/mjpeg-qscale-tests-encode_time.png)  `-qscale:v` values against encoding time. |
| ![](enctests/reference-results/mjpeg-qscale-tests-filesize.png) `-qscale:v` values against file size. |
| ![](enctests/reference-results/mjpeg-qscale-tests-vmaf_harmonic_mean.png) `-qscale:v` values against VMAF harmonic mean. |
| ![](enctests/reference-results/mjpeg-qscale-tests-psnr_y_harmonic_mean.png) `-qscale:v` values against PSNR-Y harmonic mean. |

## Alternative approach

You can generate the individual JPEG files with another tool and then use FFmpeg to stitch them together. For example, to convert a series of PNG frames to JPEG, you can use `oiiotool`:

```console
oiiotool -v --parallel-frames -i PNGFILES.%05d.png --compression jpeg:95 -o JPEGFILES.%05d.jpg
```

and then stitch them together with:

```console
ffmpeg -f image2 -framerate 24 -i JPEGFILES.%05d.jpg -vcodec copy outputfile.mov
```

This gives you finer-grained control over the quality setting, but less control over the JPEG compression, since the output is always YUV420, whereas FFmpeg gives you more.

An exact mapping between `-qscale` and JPEG quality is hard to get: the best `-qscale` setting, 2, roughly maps to a JPEG quality of 86%, so for higher quality use this approach. Settings below 95% do produce artifacts, so use it only if you *have* to use JPEG; a 10-bit encoder would be better.

Below is a comparison of JPEG compression against file size for a 200-frame HD image sequence.
![](enctests/reference-results/mjpeg-compression-tests-filesize.png)
