---
layout: default
title: FFmpeg Frame Sequences Specification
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

Specify frame sequences carefully: an image sequence lacks metadata that a movie container (e.g. MP4 or MOV) normally carries.

FFmpeg will convert an image sequence using the [image2](https://ffmpeg.org/ffmpeg-formats.html#image2-1) demuxer. It handles both the filename pattern and the frame rate.

## Image sequences

There are two approaches for defining image sequences, globbing and printf style.

### Printf image sequence definition

The conventional approach is to define the image sequence with `%d` or `%0Nd`, which specifies where the frame number should go, for example `img.%d.png`, which would match `img.0.png`, `img.1.png`, `img.2.png` ... `img.10.png`, etc.

`img.%04d.png` means the numbers must be zero-padded to 4 digits, so it would match `img.0000.png`, `img.0001.png`, `img.0002.png`, etc.

By default, the frame number is expected to start from 0, but you can define it with the flag: `-start_number`, e.g.:

```console
ffmpeg -start_number 1 -i img.%04d.png foo.mov
```

This starts at `img.0001.png`.

If not defined, the sequence ends at the last continuous frame, so a missing frame stops it there.
You can define the number of frames to capture using the `-frames:v` flag.

In a Windows batch file, `%` has a special meaning, so escape it as `%%`, e.g.:

```console
ffmpeg -start_number 1 -i img.%%04d.png foo.mov
```

### Globbing image sequence definition

Globbing is easier for a block of frames because you don't need to specify the first frame.

```console
ffmpeg -pattern_type glob -i "img.*.png" foo.mov
```

This matches all files that start with `img.` and end with `.png`. Globbing is not available in FFmpeg builds for Windows.

## Frame Rate

The following aliases can be used as values for `-r` or `-framerate`.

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

Prefer a fractional rate or one of the aliases above: `-r 30000/1001` is more precise than 29.97.

Other common fractional rates not defined with presets include:

| Rate | Notes |
| --- | --- |
| 60000/1001 | 59.94 fps equivalent |
| 120000/1001 | 119.88 fps equivalent |

If not specified, the default is 25 fps (`pal`).

For image sequences, prefer `-framerate`. The FFmpeg documentation says that `-r` as an input option is not the same as the `-framerate` option of input formats such as image2 (it used to be in older versions), and to use `-framerate` if in doubt. The examples on this site use `-framerate` for image sequences.

## Looping

Loop the input with `-loop 1`, e.g.:

```console
ffmpeg -y -pattern_type glob -loop 1 -framerate ntsc -i "inputfile.*.png" -pix_fmt yuv444p10le  -frames:v 100  outputfile.mov
```

With a looping input, limit the number of output frames. `-frames:v 100` is an output option, so it goes before the output file. FFmpeg rejects it before `-i`.
