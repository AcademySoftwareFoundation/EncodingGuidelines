---
layout: default
title: FFmpeg Frame Sequences Specification
description: "How to give FFmpeg an image sequence: printf and glob filename patterns, start frame, frame rate and looping."
nav_order: 2
parent: Encoding Overview

---

# FFmpeg Frame Sequences Specification

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

An image sequence lacks the metadata that a movie container (e.g. MP4 or MOV) normally carries, so you need to specify the filename pattern and the frame rate carefully. FFmpeg reads image sequences with the [image2](https://ffmpeg.org/ffmpeg-formats.html#image2-1) demuxer.

## Image sequences

There are two approaches for defining image sequences, globbing and printf style.

### Printf image sequence definition

The conventional approach is to define the image sequence with `%d` or `%0Nd`, which specifies where the frame number should go:

| Pattern | Matches |
| --- | --- |
| `img.%d.png` | `img.0.png`, `img.1.png`, `img.2.png` ... `img.10.png`, etc. |
| `img.%04d.png` (numbers zero-padded to 4 digits) | `img.0000.png`, `img.0001.png`, `img.0002.png`, etc. |

By default, FFmpeg looks for the first frame from 0 to 4 (`-start_number_range`, default 5). If the sequence starts
later, for example at 1001, set the first frame with `-start_number`; without it, FFmpeg stops with "Could find no
file ... in the range 0-4":

```console
ffmpeg -start_number 1001 -i img.%04d.png foo.mov
```

This starts at `img.1001.png`. The examples in this section only show the input options; for a complete command,
with the color conversion and pixel format, see the [Encoding Cheatsheet](Quickstart.html).

If not defined, the sequence ends at the last continuous frame, so a missing frame stops it there.
You can define the number of frames to capture using the `-frames:v` flag.

In a Windows batch file, `%` has a special meaning, so escape it as `%%`, e.g.:

```console
ffmpeg -start_number 1001 -i img.%%04d.png foo.mov
```

### Globbing image sequence definition

Globbing is easier for a block of frames because you don't need to specify the first frame.

```console
ffmpeg -pattern_type glob -i "img.*.png" foo.mov
```

This matches all files that start with `img.` and end with `.png`. Globbing needs `glob()` from the C library, so it is not available in typical Windows builds (FFmpeg reports "globbing is not supported by this libavformat build"; not tested on Windows here).

## Frame Rate

For image sequences, use `-framerate` (the examples on this site do). The FFmpeg documentation says that `-r` as an input option is not the same as the `-framerate` option of input formats such as image2 (it used to be in older versions), and to use `-framerate` if in doubt. If not specified, the default is 25 fps (`pal`).

Either option takes a fractional rate, which is more precise than a decimal (`-framerate 30000/1001` rather than 29.97), or one of these aliases:

| Alias | Rate | Notes |
| --- | --- | --- |
| ntsc | 30000/1001 | 29.97 fps equivalent. |
| pal | 25| |
| qntsc | 30000/1001 | VCD compliant NTSC - 29.97 fps |
| qpal |  25 | VCD compliant PAL |
| sntsc | 30000/1001 | square pixel NTSC - 29.97 fps  |
| spal |   25 | square pixel PAL |
| film |  24 | |
| ntsc-film |  24000/1001 |  23.98 fps |
| (none) | 60000/1001 | 59.94 fps equivalent |
| (none) | 120000/1001 | 119.88 fps equivalent |

## Looping

Loop the input with `-loop 1`, e.g.:

```console
ffmpeg -y -pattern_type glob -loop 1 -framerate ntsc -i "inputfile.*.png" \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
    -pix_fmt yuv444p10le -frames:v 100 outputfile.mov
```

With a looping input, limit the number of output frames. `-frames:v 100` is an output option, so it goes before the output file. FFmpeg rejects it before `-i`.
