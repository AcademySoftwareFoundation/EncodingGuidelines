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

VP8 is an open-source, royalty-free codec developed by On2 Technologies ([Wikipedia](https://en.wikipedia.org/wiki/VP8)) (later acquired by Google) and now maintained as part of the [WebM Project](https://www.webmproject.org/). It only encodes 8-bit 4:2:0 (plus alpha), and is normally stored in WebM (MKV and IVF also work). It can reach quality similar to H.264, but typically not at the same compression ratio. Consider [VP9](EncodeVP9.html) instead, which is a considerably better codec. VP8 can carry an alpha channel (`-pix_fmt yuva420p`) in WebM or MKV. FFmpeg needs `-auto-alt-ref 0` to encode it (otherwise it fails with "Transparency encoding with auto_alt_ref does not work"), and `-c:v libvpx` before `-i` to decode it: FFmpeg's built-in VP8 decoder ignores the alpha (FFmpeg 6.1.6 and 9.1).

See the [FFmpeg VP8 encoding guide](https://trac.ffmpeg.org/wiki/Encode/VP8) and the [libvpx encoder parameters](https://www.webmproject.org/docs/encoder-parameters/).

VP8 is reported to play in Chrome, Edge and Firefox. We have not tested it: VP8 is not in our [browser tests](tests/codec_web_tests/codec_web_results.html).

VP8 is supported in the MKV and WebM containers, but not in MOV or MP4.

## libvpx

`libvpx` has a limited range of pixel formats:
`yuv420p` and `yuva420p`

Example encoding:

<!---
name: test_vp8
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): just above the zscale result for this command (chip chart p99 4, mean 0.127; bars
     # p99 0, mean 0.003; white 0), the same on 6.0 to 9.1 (2026-12-11). The same command with scale (white 2.6 chip
     # chart, 3.96 bars), or with no filter, fails white_error.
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
-crf 20 -qmin 0 -qmax 50 -quality good -b:v 200M -speed 4
```

| Flag | Description |
| --- | --- |
| **`-crf 20`** | The constant quality rate factor, similar to H.264's. VP8's `-crf` runs from 4 to 63 by default (0 to 63 with `-qmin 0`), against 0 to 51 for `libx264`, so you may need to test. |
| `-qmin 0 -qmax 50` | The quantizer range `-crf` has to stay within. The default `-qmin` is 4, so `-crf` values below 4 fail without `-qmin 0`. |
| `-quality good` | May need more testing, but so far `-quality best` increased the encoding time without raising the VMAF score (already high at these `-crf` values). |
| `-b:v 200M` | Unlike with H.264 and VP9 you need to set the bit rate: without it FFmpeg caps the average at 256 kbit/s. Set it high, and it only acts as a ceiling. |
| `-speed 4` | With `-quality good`, higher values encode faster but usually give larger files. With `-quality best` it is ignored: the file is the same size at every speed (6.1.6 and 9.1). |

It's possible you might want to change the [GOP](https://aws.amazon.com/blogs/media/part-1-back-to-basics-gops-explained/#:~:text=Simply%20put%2C%20a%20GOP%20is,30%20frames%2C%20or%201%20second.) values (changed with the `-g` flag): by default `libvpx` puts a keyframe every 128 frames (FFmpeg 6.1.6 and 9.0.2).

### CRF Comparison

Below is a comparison of different `-crf` values, with `-quality good -speed 2 -qmin 0 -qmax 50` and `-b:v 200M` (FFmpeg 9.0.2).

| ![](enctests/reference-results/vp8-crf-test-encode_time.png)  CRF values against encoding time. |
| ![](enctests/reference-results/vp8-crf-test-filesize.png) CRF values against file size. |
| ![](enctests/reference-results/vp8-crf-test-vmaf_harmonic_mean.png) CRF values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp8-crf-test-psnr_y_harmonic_mean.png) CRF values against PSNR Y harmonic mean. |

### Speed Comparison

Below is a comparison of different `-speed` values, `-quality good` vs. `-quality best`, with `-crf 20 -qmin 0 -qmax 50` and `-b:v 200M` (FFmpeg 9.0.2).

With `-quality good`, `-speed 4` encoded about 3 times faster than `-speed 0`. For three of the four clips the file was also 8 to 44% larger; for the fountains clip it was 21% smaller, at about 1 dB lower PSNR. With `-quality best`, `-speed` is ignored: every speed gives the same file size and quality, with no measurable gain over `good` at `-speed 0`, and takes 1.3 to 1.8 times as long.

| ![](enctests/reference-results/vp8-speed-tests-encode_time.png)  Speed values against encoding time. |
| ![](enctests/reference-results/vp8-speed-tests-filesize.png) Speed values against file size. |
| ![](enctests/reference-results/vp8-speed-tests-vmaf_harmonic_mean.png) Speed values against VMAF harmonic mean. |
| ![](enctests/reference-results/vp8-speed-tests-psnr_y_harmonic_mean.png) Speed values against PSNR Y harmonic mean. |
