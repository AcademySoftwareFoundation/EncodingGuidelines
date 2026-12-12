---
layout: default
nav_order: 4.3
title: ProRes Encoding
description: "ProRes encoding with prores_ks and prores_videotoolbox in FFmpeg: recommended commands, profiles, quality settings, and reading ProRes back to RGB."
parent: Codec Comparisons
---

# ProRes <a name="prores"></a>

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

FFmpeg's ProRes encoders are `prores_ks`, `prores_aw` (also available as `prores`), `prores_ks_vulkan` (FFmpeg 8.1
and later, in builds with Vulkan) and `prores_videotoolbox` (macOS, FFmpeg 5.0 and later), which uses the ProRes
hardware on Apple Silicon chips that have it. Decoding through VideoToolbox is separate (`-hwaccel videotoolbox`).

If you are doing lighting or compositing reviews the recommendation is to use `prores_ks` with `-profile:v 3`. If you are able we would recommend using [OpenAPV](EncodeOpenAPV.html) or `prores_videotoolbox` over `prores_ks`, and look at a 4:4:4 10-bit or 12-bit encode. In our tests `prores_videotoolbox` gave 1 to 3.4 dB higher PSNR Y' than
`prores_ks` at the same profile and the same or smaller file size (VMAF was marginally lower, and too close to 100 to
tell them apart).

The two encoders we are reviewing are:

* [`prores_ks`](#prores_ks)
* [`prores_videotoolbox`](#prores_videotoolbox) - only available on macOS.

## Prores_ks

While ProRes supports up to 12 bits, `prores_ks` (and `prores_aw`) only take 10-bit input. `prores_videotoolbox`
accepts 16-bit input (`p216le`, `p416le`) and keeps more than 10 bits: on a 12-bit ramp, its error was about a third of
what rounding to 10 bits gives (FFmpeg 6.1.6, 9.0.2 and 9.1). It can decode to more than 10 bits (see [https://github.com/ColorlabMD/Prores-BitDepth](https://github.com/ColorlabMD/Prores-BitDepth) )

Supported pixel formats: `yuv422p10le`, `yuv444p10le`, `yuva444p10le`

Example encode:

<!---
name: test_proresks
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command: p99 0/2, mean 0/0.06 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10; the stored results on the bars are the same on 6.0 to 9.1). With scale it fails white_error (+3.0/+3.51) and mean_error (0.54/0.75). No max_error: lossy codec (15 on the chip chart).
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 3
     - assert: less
       value: mean_error_10bit
       less: 0.15
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: iec61966-2-1
     - assert: stringmatch
       value: colr
       string: nclc 1/13/1
-->
```console
ffmpeg -framerate 24 -start_number 100 -i inputfile.%04d.png \
         -pix_fmt yuv422p10le -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -frames:v 100 -c:v prores_ks -profile:v 3 -vendor apl0 \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
        -y outputfile.mov
```

{: .note }
> These examples convert with `zscale`, which needs FFmpeg built with zimg; see [FFmpeg zscale Filter](EncodeZscale.html). The `scale` filter (libswscale) puts white at 943 instead of 940 when converting a 10-bit or higher source to limited range. ProRes takes its color tags from the frames, so `setparams` sets the primaries and transfer function; the `-color_*` flags are harmless but not needed. The comparison graphs further down this page were made from 10-bit DPX frames converted with `zscale` (FFmpeg 9.0.2, December 2026).

Useful options:

| --- | --- |
| `-profile:v 4444xq` | Which ProRes encoding profile to use, see below |
| `-qscale:v 3` | A fixed quantizer for the whole frame, 1 (highest quality) to 64; above 64 the encoder stops with `too large quantiser, maximum is 64`. 0, or leaving it out, uses the profile's rate control instead (see below). |
| `-vendor apl0` | Writes Apple's creator ID into each ProRes frame header in place of `Lavc`, so tools such as MediaInfo report the writing library as Apple. It does not change the MOV header (still `FFMP`) or the pixels; whether any application treats such files differently is untested. `prores_videotoolbox` writes `apl0` itself. |
| `-alpha_bits 16` | Number of bits for the alpha channel (default 16) |

To extract a still from a ProRes file, or to add color tags to one, see [Reading ProRes back to RGB](#reading-prores-back-to-rgb).

### Prores_ks profile

Profile values can be one of:

| Profile | Number | Chroma | Data Rate HD @ 29.97 | Description |
|:----------|:-----------|:-----------|:-----------|:-----------|
| proxy | 0 | 4:2:2 | 45Mbps | Proxy |
| lt | 1 | 4:2:2 | 102Mbps | Light |
| standard | 2 | 4:2:2 | 147Mbps | Standard |
| hq | 3 | 4:2:2 | 220Mbps | High Quality 10-bit |
| 4444 | 4 | 4:4:4:4 | 330Mbps | High quality mastering format, for RGB or Y'CbCr sources (FFmpeg's ProRes encoders take Y'CbCr only, so RGB is converted). Also supports a 16-bit mathematically lossless alpha. |
| 4444xq | 5 | 4:4:4:4 | 500Mbps | High quality mastering format, supports up to 12-bit, and 16-bit alpha. `prores_ks` takes only 10-bit input; `prores_videotoolbox` keeps more. |

See [https://support.apple.com/en-us/HT202410](https://support.apple.com/en-us/HT202410)

To compare them, each profile at its own data rate (no `-qscale:v`), on four 200-frame Chimera clips at 25 fps.
VMAF is not shown: it was 99.99 for every profile, so it cannot tell them apart at these data rates. PSNR Y' rises by
about 1.5 to 6 dB per step, from 39-44 dB for Proxy to 57-59 dB for 4444 XQ, and 4444 XQ is about 45% larger than 4444.

| ![](enctests/reference-results/prores-test-encode_time.png)  Profile values against encoding time. | ![](enctests/reference-results/prores-test-filesize.png) Profile values against file size. |
| ![](enctests/reference-results/prores-test-psnr_y_harmonic_mean.png) Profile values against PSNR Y' harmonic mean (quality). |

### Prores_ks -qscale:v comparison

Without `-qscale:v`, `prores_ks` aims at a data rate set by the profile, and picks a quantizer for each slice (for
422 HQ and above it starts in the range 1-6, and goes higher only where a slice would not otherwise fit). With
`-qscale:v N` it uses quantizer N everywhere and ignores the profile's data rate, so the profile then only chooses
the quantization matrix and what the file says it is. N is 1 to 64, and higher values are coarser.

Single 1920x1080 frames from two of the Chimera clips, with the data rate as it would be at 24 fps and the PSNR of
Y' (FFmpeg 9.0.2; 6.1.6 and 9.1 gave the same). The clips and frames used were not recorded: a re-measurement on
`chimera_cars` and `chimera_wind` gave similar figures, while `chimera_fountains`, which has more fine detail, needs
much more (up to 456 Mb/s for 422 HQ at `-qscale:v 1`). The "not set" rates are the profiles' targets, so they do not
depend on the clip.

| `-qscale:v` | 422 HQ, data rate | 422 HQ, PSNR Y' | 4444, data rate | 4444, PSNR Y' |
| :--- | ---: | ---: | ---: | ---: |
| not set | 186 Mb/s | 54.0 - 54.2 dB | 278 Mb/s | 57.2 dB |
| 1 | 368 - 398 Mb/s | 64.8 dB | 431 - 464 Mb/s | 64.5 dB |
| 2 | 237 - 266 Mb/s | 59.4 - 59.6 dB | 272 - 301 Mb/s | 59.3 - 59.4 dB |
| 4 | 132 - 164 Mb/s | 54.5 - 54.8 dB | 154 - 183 Mb/s | 54.4 - 54.7 dB |
| 9 | 65 - 90 Mb/s | 49.9 - 50.2 dB | 75 - 98 Mb/s | 49.8 - 50.1 dB |
| 13 | 48 - 71 Mb/s | 47.9 - 48.1 dB | 54 - 77 Mb/s | 47.9 - 48.1 dB |

So for 422 HQ, leaving `-qscale:v` out is roughly equivalent to `-qscale:v 4`, but with a steady data rate.
`-qscale:v 9` is well below the HQ data rate, closer to ProRes 422 LT.

To help pick `-qscale:v` values, we ran the [Test Framework](enctests/README.html) through some of the [reference media](enctests/sources/enc_sources/README.html).

| ![](enctests/reference-results/prores-qscale-tests-encode_time.png)  `-qscale:v` values against encoding time. |
| ![](enctests/reference-results/prores-qscale-tests-filesize.png) `-qscale:v` values against file size. |
| ![](enctests/reference-results/prores-qscale-tests-psnr_y_harmonic_mean.png) `-qscale:v` values against PSNR Y' harmonic mean (quality). VMAF is not shown: it stays at 99.99 and even rises slightly as `-qscale:v` gets coarser, so it does not track quality at these data rates. |

## prores_videotoolbox {#prores_videotoolbox}

On macOS with FFmpeg 5.0 or higher, you can use Apple's VideoToolbox to encode ProRes (tested on an Apple Silicon
M2; whether it works on Macs without ProRes hardware, such as the base M1, has not been tested):

<!---
name: test_prores_videotoolbox
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command: p99 0/1, mean 0/0.05 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10). With scale it fails white_error (+3.0/+3.51) and mean_error (0.54/0.73). No max_error: lossy codec.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 2
     - assert: less
       value: mean_error_10bit
       less: 0.1
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: bt709
     - assert: stringmatch
       value: colr
       string: nclc 1/1/1
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png  \
         -pix_fmt yuv422p10le \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,format=yuv422p10le,setparams=color_primaries=bt709:color_trc=bt709" \
        -frames:v 100 -c:v prores_videotoolbox -profile:v 3  \
        -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 outputfile.mov

```

For sRGB, use `setparams=...:color_trc=iec61966-2-1`. From FFmpeg 7.1, `prores_videotoolbox` writes it to both the
`colr` atom and the ProRes frame header. On 6.1.6 and 7.0 only the `colr` atom gets it, and the frame header says
unspecified primaries and transfer whatever you set; the 6.0 build rejects sRGB. The example uses `bt709`, which
works on every version. Tested on 6.0 to 9.1.

The `format=yuv422p10le` after `zscale` matters: `prores_videotoolbox` takes a semi-planar format (`p210le`) that
`zscale` cannot output, so without it FFmpeg leaves `zscale`'s output as RGB and converts with libswscale instead
(white at 943). With it, libswscale only repacks the planes. Tested on FFmpeg 6.1.6, 9.0.2 and 9.1. With neither
`format=` nor `-pix_fmt`, VideoToolbox picks 4:4:4 (`p410le`) and white is 944.

### Prores_videotoolbox profile

The profiles and data rates are the same as for [`prores_ks`](#prores_ks-profile), except that the XQ profile is called `xq` rather than `4444xq`.

## Reading ProRes back to RGB {#reading-prores-back-to-rgb}

To extract a still from a ProRes file, convert it with `zscale`:

```console
ffmpeg -i INPUTFILE.mov -frames:v 1 -vf "zscale,format=gbrp16le" -pix_fmt rgb48be OUTPUTFILE.png
```

Decoding ProRes to 16-bit PNG and comparing with the RGB it was made from (errors in 10-bit code values, away from
edges; `prores_ks` at `-qscale:v 1`, tagged BT.709):

| Conversion | 422 HQ | 4444 |
| :--- | :--- | :--- |
| No filter | 12.3 max, 1.26 mean | 7.8 max, 1.27 mean |
| `scale=in_color_matrix=bt709:out_color_matrix=bt709`, with `-sws_flags spline+accurate_rnd+full_chroma_int` | 19.6 max, 1.27 mean | 7.8 max, 1.27 mean |
| `zscale,format=gbrp16le` | 5.5 max, 0.35 mean | 4.1 max, 0.35 mean |

The results were identical on 6.1.6, 7.0, 7.1.5, 8.1, 9.0.2 and 9.1. Telling `scale` the matrix gains nothing for a tagged file, and libswscale also
puts the chroma of 4:2:2 ProRes in the wrong place ([Chroma Siting](ChromaSiting.html#reading-back-to-rgb)).

`zscale` needs the file to say what its matrix is, and gives no output for a file with no tags. You can add them to
an existing ProRes file without re-encoding:

```console
ffmpeg -i INPUTFILE.mov -c copy \
   -bsf:v prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709 \
   OUTPUTFILE.mov
```

`zscale` then accepts the file (tested on 6.0 to 9.1). `ffprobe` shows the new tags from 8.1. The bitstream filter
changes only the ProRes frame header, not the MOV `colr` atom, so tools that read only the container still see no
tags. This only changes the label, so use it only if the pixels really are BT.709: an encode with no color settings
and no conversion filter is converted as BT.601.
