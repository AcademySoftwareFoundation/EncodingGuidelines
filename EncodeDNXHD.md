---
layout: default
nav_order: 4.4
title: DNxHD Encoding
description: "DNxHR and DNxHD encoding in FFmpeg: profiles, resolutions, RGB support, and making OP1a and OP-Atom MXF files for Avid."
parent: Codec Comparisons
---


# DNxHD/DNxHR

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

Avid [DNxHD](https://en.wikipedia.org/wiki/Avid_DNxHD) ("Digital Nonlinear Extensible High Definition") is a lossy post-production codec intended for editing and as a presentation format.

A fixed set of resolutions, frame rates and bit rates is supported; see [AVID Resolutions](#dnxhd-profiles) for a list, and these are commonly requested by Editorial. However, we recommend using the DNxHR version of the codec, since it supports image sizes larger than HD, more flexible frame rates and bit rates of up to 3730Mbit/s in Avid's table (DNxHR 444 at 4096x2160, 59.94 fps; FFmpeg also encodes larger frames, which give proportionally more; see [DNxHR-Codec-Bandwidth-Specifications](https://kb.avid.com/pkb/articles/en_US/white_paper/DNxHR-Codec-Bandwidth-Specifications)).

Supported pixel formats: `yuv422p`, `yuv422p10le`, `yuv444p10le`, `gbrp10le`

{: .note }
> The Y'CbCr examples on this page convert with `zscale`, not `scale` (libswscale), which centers the 4:2:2 chroma
> where these formats expect it co-sited (in MXF it is also labeled co-sited) and puts white at 943 instead of 940
> from 10-bit sources. See [Chroma Siting](ChromaSiting.html) and [FFmpeg zscale Filter](EncodeZscale.html). If your
> FFmpeg has no `zscale`, see the fallback in [FFmpeg Version Changes](FFmpegChanges.html#recommended-commands).

Example encoding:

<!---
name: test_dnxhd_mov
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
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png -frames:v 200 -c:v dnxhd \
    -pix_fmt yuv422p10le -profile:v dnxhr_hqx \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=bt709" \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -y  outputfile.mov
```

## FFmpeg DNxHR Profiles

| Profile name | Profile description | Profile # | Pix Fmt | Bit Depth | Compression Ratio |
| :---------- | :----------- | :----------- | :----------- | :----------- | :----------- |
| dnxhr_lb | Low Bandwidth | 1 | Y'CbCr 4:2:2 (yuv422p) | 8 | 22:1 |
| dnxhr_sq | Standard Quality | 2 | Y'CbCr 4:2:2  (yuv422p) | 8 | 7:1 |
| dnxhr_hq | High Quality | 3 | Y'CbCr 4:2:2  (yuv422p) | 8 | 4.5:1 |
| dnxhr_hqx | High Quality, 10-bit | 4 | Y'CbCr 4:2:2  (yuv422p10) | 12 (*) | 5.5:1 |
| dnxhr_444 | DNxHR 4:4:4 | 5 | Y'CbCr 4:4:4 or RGB  (yuv444p10, gbrp10) | 12 (*) | 4.5:1 (Avid's nominal figure; FFmpeg measured 4.3:1) |

There are no significant flags, since quality is adjusted automatically to fit the compression ratio, and the bit-rate flag has no effect. For more bit-rate control, see the [DNxHD settings](#dnxhd-profiles) below.

(*) The codec supports 12-bit, but FFmpeg only encodes 10-bit image data.

### DNxHR resolutions

The DNxHR profiles accept any frame size from 256x120 upwards, and the bit-rate scales with the frame size. Tested
on FFmpeg 6.0, 7.1.5, 9.0.2 and 9.1:

* Sizes from 256x120 to 8192x4320 encoded with `dnxhr_hq`, including non-standard sizes such as 2048x858 and
  1998x1080; the other four profiles were checked at 4096x2160.
* Anything smaller than 256x120 is rejected ("Input dimensions too small"). We found no upper limit: 16384x8640 ran
  out of memory rather than being refused.
* Odd sizes work in FFmpeg (1921x1081 round-tripped in 4:2:2 and 4:4:4), but we have not checked Avid or Resolve, so
  even dimensions are the safer choice for delivery.

This is the difference from DNxHD, which only accepts four frame sizes; see [DNxHD Profiles](#dnxhd-profiles).

Note: we have sometimes seen DNxHD QuickTime files that Blackmagic devices (e.g. the HyperDeck Studio) could not read, so there may be cases where you will need to use Resolve or Adobe Media Encoder to create compatible media.

## FFmpeg RGB support

The `dnxhr_444` profile can also store RGB directly (`gbrp10le`), with no Y'CbCr conversion:

<!---
name: test_dnxhd_rgb
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the result of this command (no conversion): p99 0/1, mean 0/0.09, max 2 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10).
   - testtype: assertresults
     tests:
     - assert: less
       value: p99_error_10bit
       less: 2
     - assert: less
       value: mean_error_10bit
       less: 0.15
     - assert: less
       value: max_error_10bit
       less: 4
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: bt709
     - assert: stringmatch
       value: colr
       string: nclc 1/1/0
-->
```console
ffmpeg -y -framerate 24 -i inputfile.%04d.png -frames:v 100 \
     -c:v dnxhd -profile:v dnxhr_444 \
     -vf "setparams=color_primaries=bt709:color_trc=bt709" \
     -color_primaries bt709 -color_range pc -color_trc bt709 -colorspace rgb \
     -pix_fmt gbrp10le outputfile.mov
```

## AVID friendly MXF

There are two types of MXF files, OP-Atom and OP1a. OP-Atom is designed for a single piece of media, whether it's audio or video, so a clip with both would be split into two sections. OP1a is a streaming format, where the audio and video streams are interleaved (see [MXF](https://web.archive.org/web/20121119151859/http://www.avid.com/static/resources/common/documents/mxf.pdf)).

### OP1a MXF

OP1a can carry video and audio together in one file; use it for mixed deliveries, or when the recipient doesn't need OP-Atom.

<!---
name: test_dnxhd_op1a_mxf
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command (8-bit output): p99 0/4, mean 0.002/0.07 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10). With scale it fails white_error (+3.96/+2.16) and mean_error (0.62/0.84). No max_error: lossy codec.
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
       less: 0.1
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: bt709
-->
```console
ffmpeg -y -framerate 24 -start_number 2500 -i inputfile.%04d.png  -frames:v 100 \
    -pix_fmt yuv422p \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=bt709" \
    -c:v dnxhd -profile:v dnxhr_sq \
      -metadata material_package_name="MY CLIP"  -timecode 01:00:20:00 \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709  \
    outputfile.mxf
```

These can be imported directly into Avid, although it will need to do some unpacking. For the fastest import you probably want to use OP-Atom (see below). To set a reel name, add `-metadata reel_name=...` (FFmpeg 4.0 and later; see [Reel Name](EditorialWorkflow.html#reel-name)). For other bin metadata, put the media in an AAF (see [AAF Creation](EditorialWorkflow.html#aaf-creation)).

### OP-Atom MXF

Avid prefers deliveries in MXF using the OP-Atom format. Generating OP-Atom used to need a separate application; FFmpeg has done it since 2.6 (2015) with `-f mxf_opatom`. This works for a single piece of media (i.e. just video, or audio, not both).

<!---
name: test_dnxhd_opatom_mxf
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command (8-bit output): p99 0/4, mean 0.002/0.07 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10). With scale it fails white_error (+3.96/+2.16) and mean_error (0.62/0.84). No max_error: lossy codec.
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
       less: 0.1
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: bt709
-->
```console
ffmpeg -y -framerate 24 -i inputfile.%04d.png -frames:v 100 \
    -pix_fmt yuv422p \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=bt709" \
    -c:v dnxhd -profile:v dnxhr_sq \
      -metadata material_package_name="MY CLIP"  -timecode 01:00:20:00 \
      -f mxf_opatom \
      -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
       outputfile.mxf
 ```

Typically you will want "MY CLIP" to match the outputfile, but it's not necessary. FFmpeg writes `material_package_name` and the timecode, but it has no MXF field for other keys such as a project name: `-metadata project=...` is silently dropped (see [Adding Metadata](EncodingMetadata.html#mxf) for the `comment_` workaround). A reel name can be set with `-metadata reel_name=...` (FFmpeg 4.0 and later, also with `mxf_opatom`; see [Reel Name](EditorialWorkflow.html#reel-name)). For other bin metadata, put the media in an AAF (see [AAF Creation](EditorialWorkflow.html#aaf-creation)).

See [Avid Media Composer Workflow](EditorialWorkflow.html#avid-media-composer-workflows) for other workflows such as AAF creation, and [John Warburton's blog post](https://johnwarburton.net/blog/?p=50731).

## DNxHD Profiles

Without a `dnxhr_*` profile, the encoder writes DNxHD, which is chosen by bit-rate (`-b:v`) and only exists for four
frame sizes: 1920x1080, 1440x1080, 1280x720 and 960x720. The frame size, bit-rate and pixel format have to match one
of the rows in the table below exactly. Anything else, including a missing `-b:v`, stops with "video parameters
incompatible with DNxHD" followed by the list of combinations your build accepts (FFmpeg 6.0 to 9.1: 2048x1080 and
3840x2160 at 175M were rejected, as was 1920x1080 at 100M). For any other frame size use DNxHR; see
[DNxHR resolutions](#dnxhr-resolutions).

Example of DNxHD at 175Mbps, `yuv422p10`, 1920x1080:

<!---
name: test_dnxhd_profile
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command: p99 1/2, mean 0.01/0.20 on the bars and chip chart (FFmpeg 6.1.6 and 9.1, 2026-12-10). With scale it fails white_error (+3.0/+3.51) and mean_error (0.54/0.80). No max_error: lossy codec.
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
       less: 0.3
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
ffmpeg -y -framerate 24 -i inputfile.%04d.png -frames:v 100 \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=bt709" \
    -pix_fmt yuv422p10 -c:v dnxhd -b:v 175M \
     -color_primaries bt709 -color_range tv -color_trc bt709 -colorspace bt709 \
      outputfile.mov
```

The table lists the combinations FFmpeg prints (the same list on 6.0, 7.1.5, 9.0.2 and 9.1), grouped
by Avid compression ID (CID), with the bytes per frame from `libavcodec/dnxhddata.c`.

Each variant writes a fixed number of bytes per frame, and `-b:v` only chooses the variant: FFmpeg does not check the
frame rate. The real data rate is the frame size times your frame rate, so `-b:v 185M` at 24 fps gives 176 Mb/s,
and `-b:v 145M` at 50 fps gives 242 Mb/s (measured on 6.0 to 9.1). The frame rates in the table are the ones each `-b:v`
value is named after. For 1440x1080p, 84M and 100M correspond to 25 and 29.97 fps; the other 960x720 and 1440x1080
values do not line up with a standard frame rate.

| Resolution | CID | Pix Format | Bytes per frame | `-b:v` (frame rate) |
| :--- | :--- | :--- | ---: | :--- |
| 1920x1080p | 1235 | yuv422p10 | 917504 | 175M (23.98, 24), 185M (25), 365M (50), 440M (59.94, 60) |
| 1920x1080p | 1238 | yuv422p | 917504 | 175M (23.98, 24), 185M (25), 220M (29.97), 365M (50), 440M (59.94, 60) |
| 1920x1080p | 1237 | yuv422p | 606208 | 115M (23.98, 24), 120M (25), 145M (29.97), 240M (50), 290M (59.94, 60) |
| 1920x1080p | 1253 | yuv422p | 188416 | 36M (23.98, 24, 25), 45M (29.97), 75M (50), 90M (59.94, 60) |
| 1920x1080i | 1241 | yuv422p10 | 917504 | 185M (25), 220M (29.97) |
| 1920x1080i | 1243 | yuv422p | 917504 | 185M (25), 220M (29.97) |
| 1920x1080i | 1242 | yuv422p | 606208 | 120M (25), 145M (29.97) |
| 1440x1080i | 1244 | yuv422p | 606208 | 120M (25), 145M (29.97) |
| 1280x720p | 1250 | yuv422p10 | 458752 | 90M (23.98, 24, 25), 180M (50), 220M (59.94, 60) |
| 1280x720p | 1251 | yuv422p | 458752 | 90M (23.98, 24, 25), 110M (29.97), 180M (50), 220M (59.94, 60) |
| 1280x720p | 1252 | yuv422p | 303104 | 60M (23.98, 24, 25), 75M (29.97), 120M (50), 145M (59.94, 60) |
| 960x720p | 1258 | yuv422p | 212992 | 42M, 60M, 75M, 115M |
| 1440x1080p | 1259 | yuv422p | 417792 | 63M, 84M (25), 100M (29.97), 110M |
| 1440x1080i | 1260 | yuv422p | 835584 | 80M, 90M, 100M, 110M (FFmpeg marks this one experimental: add `-strict experimental`) |

FFmpeg also lists a 1920x1080 4:4:4 variant (CID 1256, `yuv444p10`/`gbrp10`), but has refused to encode it since
2015 ("pixel format is incompatible with DNxHD profile"); for 4:4:4 or RGB use `-profile:v dnxhr_444`, which gives the
same 1835008 bytes per frame at 1920x1080.

FFmpeg has no 10-bit 1920x1080p variant at 29.97 (`-b:v 220M` with `yuv422p10` is rejected); use 8-bit or DNxHR.
The interlaced (`i`) variants are only chosen with `-flags +ildct`.

## See Also

* <https://dovidenko.com/2019/999/ffmpeg-dnxhd-dnxhr-mxf-proxies-and-optimized-media.html>
* <https://askubuntu.com/questions/907398/how-to-convert-a-video-with-ffmpeg-into-the-dnxhd-dnxhr-format>
