---
layout: default
nav_order: 4.95
title: VP8 Encoding
description: "VP8 encoding with libvpx in FFmpeg: recommended flags, CRF and speed comparisons, and why VP9 is usually a better choice."
parent: Codec Comparisons
---

# VP8

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

VP8 is an open-source, royalty-free codec developed by [On2 Technologies](<https://en.wikipedia.org/wiki/VP8>) (later acquired by Google) and now maintained as part of the [WebM Project](https://www.webmproject.org/). It only encodes to 8-bit 4:2:0, in the WebM container. It can reach quality similar to H.264, but typically not at the same compression ratio. Consider [VP9](EncodeVP9.html) instead, which is a considerably better codec. VP8 does support an alpha channel (via the `yuva420p` pixel format).

See the [FFmpeg VP8 encoding guide](https://trac.ffmpeg.org/wiki/Encode/VP8) and the [libvpx encoder parameters](https://www.webmproject.org/docs/encoder-parameters/).

VP8 has browser support in:

* Chrome
* Edge
* Firefox
* Opera

VP8 is supported in the MKV and WebM containers, but not in MOV or MP4.

## libvpx

`libvpx` has a limited range of pixel formats:
`yuv420p` and `yuva420p`

Example encoding:

<!---
name: test_vp8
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
       less: 6
     - assert: less
       value: mean_error_10bit
       less: 0.2
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: iec61966-2-1
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 \
    -c:v libvpx -crf 20 -b:v 200M -pix_fmt yuv420p \
    -qmin 0 -qmax 50 -quality good -speed 4 \
   -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
   -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1  \
     -y outputfile.webm
```

## Recommended Flags

```console
-crf 20 -quality good -b:v 200M  -speed 4  
```

| Flag | Description |
| --- | --- |
| **`-crf 20`** | The constant quality rate factor, similar to H.264's. The range is a little different to H.264, so you may need to test. |
| `-quality good` | May need more testing, but so far `-quality best` increased the encoding time without raising the VMAF score (already high at these `-crf` values). |
| `-b:v 200M` | Unlike with H.264 and VP9 you need to set the bit rate, but you can set it to a high number, and this is the max it would be. |
| `-speed 4` | Sets how efficient the compression will be, unless you are using `-quality best`. |

It's possible you might want to change the [GOP](https://aws.amazon.com/blogs/media/part-1-back-to-basics-gops-explained/#:~:text=Simply%20put%2C%20a%20GOP%20is,30%20frames%2C%20or%201%20second.) values (changed with the `-g` flag): by default `libvpx` puts a keyframe every 128 frames (FFmpeg 6.1.6 and 9.0.2).

### CRF Comparison

Below is a comparison of different `-crf` values, with `-b:v 200M` and `-quality good`.

| ![](enctests/reference-results/vp8-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/vp8-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/vp8-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp8-crf-test-psnr_y_harmonic_mean.png) CRF values against PSNR Y harmonic mean. |

### Speed Comparison

Below is a comparison of different `-speed` values, `-quality good` vs. `-quality best`, with `-crf 22` and `-b:v 200M`.

This shows that with `-quality good` the file size doesn't vary, but with increasing speed settings the encoding time goes down.

| ![](enctests/reference-results/vp8-speed-tests-encode_time.png)  Speed values against encoding time. |
| ![](enctests/reference-results/vp8-speed-tests-filesize.png) Speed values against file size. |
| ![](enctests/reference-results/vp8-speed-tests-vmaf_harmonic_mean.png) Speed values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp8-speed-tests-psnr_y_harmonic_mean.png) Speed values against PSNR Y harmonic mean. |
