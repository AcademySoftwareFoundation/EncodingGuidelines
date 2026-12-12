---
layout: default
title: Useful FFmpeg Filters
description: "FFmpeg recipes for adding audio, resizing, joining clips, stereo packing, and generating and comparing test images."
nav_order: 7
parent: Encoding Overview
---

# Useful FFmpeg Filters

Other useful things that can be done directly in FFmpeg.

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

## Other FFmpeg Resources

* [GOP values explained](https://aws.amazon.com/blogs/media/part-1-back-to-basics-gops-explained/#:~:text=Simply%20put%2C%20a%20GOP%20is,30%20frames%2C%20or%201%20second)
* [ffmprovisr](https://amiaopensource.github.io/ffmprovisr/) is a good source of friendlier descriptions and examples of common `ffmpeg` use cases.

## Audio

```console
-filter_complex "[1:0]apad" -shortest
```

Use this when an audio file might not match the length of the resulting movie. `apad` pads the audio with silence if it's shorter than the video, and `-shortest` ensures the output ends when the shortest stream (usually the video) finishes.

### Full Example: Adding Audio to a Video

```console
ffmpeg -i video.mp4 -i audio.wav \
    -c:v copy -c:a aac -b:a 192k \
    -filter_complex "[1:0]apad" -shortest output.mp4
```

## Image resizing

### Keeping the image height a multiple of 2

There may be reasons that you want to do any image resizing directly inside `ffmpeg` (e.g. when converting from another movie format). A number of the codecs require that the width and height be a multiple of 2 (and sometimes 4). The expression below will ensure that the height is set correctly, assuming the width is 1920.

```console
-vf "scale=1920:trunc(ow/a/2)*2:flags=lanczos"
```

If you are down-scaling, you will get the best results with `lanczos`; otherwise the default is `bicubic`. `lanczos` is sharper than the simpler filters, but it rings at high-contrast edges; see [Downscaling](Resizing.html) for measurements. If the input is RGB and the encoder takes Y'CbCr, `scale` also does the color conversion with libswscale; to avoid that, resize and convert in one `zscale`, where `h=-2` keeps the height even (e.g. `zscale=w=1920:h=-2:filter=lanczos:matrix=709:range=limited`, followed by `setparams`; see [FFmpeg zscale Filter](EncodeZscale.html)).

For filter choice and where in the chain to resize, see [Downscaling](Resizing.html). See also
[https://trac.ffmpeg.org/wiki/Scaling](https://trac.ffmpeg.org/wiki/Scaling).

## Concatenation of video files

See: [https://trac.ffmpeg.org/wiki/Concatenate](https://trac.ffmpeg.org/wiki/Concatenate)

This is useful for splitting long ProRes encodes into chunks across machines or processes, then merging them.

### Example: Using the Concat Demuxer

First, create a `filelist.txt`:

```text
file 'part1.mov'
file 'part2.mov'
file 'part3.mov'
```

Then run the concatenation command:

```console
ffmpeg -f concat -safe 0 -i filelist.txt -c copy output.mov
```

`-c copy` joins the streams without re-encoding, so it is fast and loses no quality.

## ffmpeg help

| Command | Description |
| --- | --- |
| `ffmpeg -formats` | list all file formats |
| `ffmpeg -muxers` | list all muxers (e.g. mp4, mov) |
| `ffmpeg -h muxer=<MUXERNAME>` | List options for a particular muxer, e.g. `ffmpeg -h muxer=mp4` |
| `ffmpeg -filters` | list all filters |
| `ffmpeg -codecs` | list all codecs (encoders and decoders) |
| `ffmpeg -encoders` | list just encoders |
| `ffmpeg -h encoder=<ENCODERNAME>` | List options for a particular encoder, e.g. `ffmpeg -h encoder=prores_ks`. This also lists the supported pixel formats. |
| `ffmpeg -h decoder=<DECODERNAME>` | List options for a particular decoder, e.g. `ffmpeg -h decoder=exr` |

## Useful Filters

FFmpeg has a very large number of filters (see [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)). Below are some that are relevant to VFX pipelines.

### stereo framepack

<https://www.ffmpeg.org/ffmpeg-filters.html#toc-framepack> - Generate a frame-packed stereoscopic video

```console
ffmpeg -i LEFT -i RIGHT -filter_complex framepack=frameseq OUTPUT
```

### SMPTE HD bars

Creates a [SMPTE HD colorbars](https://en.wikipedia.org/wiki/SMPTE_color_bars) image. The `smptehdbars` source
draws the bars directly as 8-bit Y'CbCr, limited range, with BT.709 values (75% yellow is Y' 168). It does not tag
them correctly: 6.1.6 tags the matrix as BT.709 but sets no range, primaries or transfer, and from 7.0 it tags the matrix
as BT.601 (`bt470bg`), so anything that converts the frames to RGB uses the wrong matrix (75% yellow comes out as
about 190,203,8 instead of 191,191,0; 188,203,6 with libswscale before 8.1). This looks like a bug: the filter compares its instance name, not the filter name,
with `smptehdbars`. Color flags before `-i` (e.g. `-colorspace bt709 -f lavfi -i smptehdbars...`) change neither the
pixels nor the matrix tag. Add `setparams` to the source instead, as in all the commands below (tested on 6.1.6,
7.1.5 and 9.0.2).

For accurate bars, use the [vapoursynth-colorbars](https://github.com/ifb/vapoursynth-colorbars) plugin for
[VapourSynth](https://www.vapoursynth.com/) instead. It uses the 10-bit and 12-bit Y'CbCr values tabulated in
SMPTE RP 219-2 directly, rather than calculating them, and can also make ITU-R BT.2111 HLG and PQ bars, NTSC and
PAL bars, and sizes from 720p to 8K. A script such as `bars.vpy`:

```python
import vapoursynth as vs
from vapoursynth import core

core.std.LoadPlugin("/path/to/libcolorbars.dylib")  # .so on Linux, .dll on Windows
c = core.colorbars.ColorBars(resolution=3, format=vs.YUV444P10)  # 1920x1080, 10-bit 4:4:4
c.set_output()
```

Pipe it into `ffmpeg` and tag it with `setparams`:

```console
vspipe -c y4m bars.vpy - | ffmpeg -i - \
    -vf "setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709" \
    -c:v ffv1 -level 3 smptehdbars-10bit.mkv
```

The test framework's references in
[sourceimages/rp219](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/tree/main/sourceimages/rp219)
were made this way, and the
[sourceimages README](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/sourceimages/README.md)
gives the options used and how they were validated. You can use those files directly if 1920x1080 10-bit or
12-bit BT.709 is what you need.

H.264, 8-bit 4:2:0:

```console
ffmpeg -f lavfi -i "smptehdbars=duration=1:size=1920x1080:rate=1,setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709" \
    -c:v libx264 -crf 10 smptehdbars-h264.mov
```

Uncompressed 8-bit 4:4:4 (FFmpeg 9.0 and later; the `v408` encoder was removed in 9.0, so on earlier versions use
`-c:v v408` instead of `-c:v rawvideo -pix_fmt uyva`; both write the same `v408` file):

```console
ffmpeg -f lavfi -i "smptehdbars=duration=1:size=1920x1080:rate=1,setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709" \
    -frames:v 1 -c:v rawvideo -pix_fmt uyva smptehdbars-v408.mov
```

PNG, converted to RGB with `zscale`. The bars are limited range, so the
[pluge](https://en.wikipedia.org/wiki/Picture_line-up_generation_equipment) below black is clipped to 0. Use
`format=gbrp`, not `rgb24`: zscale cannot output `rgb24`, so FFmpeg converts with libswscale instead, which gives
189,188,0 for 75% yellow on 8.0 and earlier and 191,190,0 on 8.1 and later, instead of 191,191,0.

```console
ffmpeg -f lavfi -i "smptehdbars=duration=1:size=1920x1080:rate=1,setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709" \
    -frames:v 1 -vf "zscale,format=gbrp" smptehdbars.png
```

### Zoneplate

Creates a [Zoneplate test chart](https://ffmpeg.org/ffmpeg-filters.html#zoneplate). This was introduced in FFmpeg 6.1 and is useful for testing filters.

Zoneplate is generated as full-range Y'CbCr 4:4:4 (8 to 16-bit), with no matrix tag. Ask for the bit depth you
want with `format`, so no conversion is needed:

```console
ffmpeg -f lavfi -i "zoneplate=ku=512:kv=100:kt2=0:ky2=256:kx2=556:s=wvga:yo=0:kt=11:duration=1,format=yuv444p10" \
    -strict -1 zoneplate_yuv444p10.y4m
```

If you need 4:2:0, convert it in a separate, explicit step.

To get RGB, tag the frames and convert with `zscale`. A single PNG also needs `-frames:v 1` (or `-update 1`), or
`ffmpeg` exits with an error after the first frame:

```console
ffmpeg -f lavfi -i "zoneplate=ku=512:kv=100:kt2=0:ky2=256:kx2=556:s=wvga:yo=0:kt=11:duration=1,format=yuv444p16,setparams=range=pc:colorspace=bt709" \
    -frames:v 1 -vf "zscale,format=gbrp16le" zoneplate_rgb16.png
```

Both commands give the same pixels on FFmpeg 6.1.6 and 9.1.

### Nullsrc

A dummy source video signal. The frames are all zero (Y' = Cb = Cr = 0), which displays as dark green rather than black.

Create a blank Y'CbCr H.264 file of 1024 frames:

```console
ffmpeg -r 24 -f lavfi -i nullsrc=s=1280x720,format=yuv444p -frames:v 1024 yuv444p.mov
```

Create a blank Y'CbCr 10-bit H.264 file:

```console
ffmpeg -r 24 -f lavfi -i nullsrc=s=1280x720,format=yuv444p10le -frames:v 1024 yuv444p10le.mov
```

This is commonly used with `geq`.

### geq

[geq](https://www.ffmpeg.org/ffmpeg-filters.html#geq): apply a generic equation to each pixel.

```console
ffmpeg -r 24 -f lavfi -i nullsrc=s=512x512 -pix_fmt yuv444p -frames:v 1024 -vf geq=X/2:128:128 yuv444p_ramp.mov
```

For other bit depths, add a `format` filter, for example:

```console
ffmpeg -r 24 -f lavfi -i nullsrc=s=1024x512,format=yuv444p10le -frames:v 1024 -vf geq=X:512:512 yuv444p10_ramp.mov
```

### identity

Calculate the differences between two image streams.
[toc-identity](https://www.ffmpeg.org/ffmpeg-filters.html#toc-identity)

```console
ffmpeg -i movie1.mov -i movie2.mov -lavfi identity -f null -
```

Will output a line like:

```console
 identity Y:0.430940 U:0.516449 V:0.448389 average:0.465259 min:0.452062 max:0.480941
```

Each number is the fraction of samples in that plane that are exactly equal in the two images (checked on FFmpeg 6.1.6 and 9.0.2), so 1 means identical and the Y of 0.43 above means 43% of the luma samples match. It does not measure how close the differing values are; for that, use `psnr` or `ssim`.

The two inputs must be the same resolution. If their pixel formats differ, FFmpeg silently converts one to match (with libswscale), so convert both to the same format yourself first if the result matters.

### PSNR

Obtain the average, maximum and minimum PSNR (peak signal-to-noise ratio) between two input videos.
[psnr](https://www.ffmpeg.org/ffmpeg-filters.html#psnr)

```console
ffmpeg -i movie1.mov -i movie2.mov -lavfi psnr -f null -
```

Will output a line like:

```console
PSNR y:46.121876 u:50.295497 v:48.852140 average:46.987439 min:45.790238 max:49.754820
```

### Other filters

* [stereo3d](https://www.ffmpeg.org/ffmpeg-filters.html#toc-stereo3d): re-pack an existing stereo movie into a different format.
* [lut, lutrgb and lutyuv](https://www.ffmpeg.org/ffmpeg-filters.html#toc-lut_002c-lutrgb_002c-lutyuv): apply a LUT calculated from an expression to the picture.
* [v360](https://www.ffmpeg.org/ffmpeg-filters.html#v360): convert 360-degree videos between various formats.
* [vectorscope](https://www.ffmpeg.org/ffmpeg-filters.html#toc-vectorscope)
