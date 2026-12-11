---
layout: default
title: Adding Metadata
description: "Adding custom metadata to MKV, MXF, MP4 and MOV files with FFmpeg, reading it with ffprobe, and suggested attributes for VFX."
nav_order: 6.5
parent: Encoding Overview
---

# Adding Metadata

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

The more metadata we can store in the movie files, the better: there is nothing worse than losing a sidecar file that contains critical information. If the reviewer is loading the original file, then it should be easy with OpenRV to view the associated metadata.

OpenRV was modified to show any metadata in movie files (see <https://github.com/AcademySoftwareFoundation/OpenRV/pull/504>).

This page covers how to add metadata to:

* [MKV](#mkv)
* [MXF](#mxf)
* [MP4/MOV](#mp4mov)

It also suggests [common metadata attributes](#common-metadata-values-for-vfx) for VFX movie containers.

See [Editorial Workflow](EditorialWorkflow.html) for adding timecode, which can help with frame numbers.

## Querying metadata with ffprobe

```console
ffprobe -v quiet -print_format json -show_format -show_streams \
        chimera_cars_srgb-test_mov-mjpeg_metadata.mxf
```

## Adding Metadata to movie files

The mechanism for embedding key-value metadata depends on the container.

### MKV

MKV is the most flexible container for adding arbitrary key-value strings: all values are preserved and viewable in OpenRV.

```console
ffmpeg -i input.mp4 -metadata my_custom_key="my value" -c copy output.mkv
```

### MXF

`ffmpeg` can add some custom metadata to MXF files, with important limitations:

* Standard metadata fields (like `material_package_name`, `company_name`, `product_name` and `product_version`) can be set and will persist in the output MXF file.
* Custom metadata fields (such as `project` or `artist`) specified with `-metadata key=value` are generally not written into the MXF file in a way that survives a later `ffprobe` or `ffmpeg` read, except with the workaround below.
* Workaround: if you prefix your custom metadata keys with `comment_` (e.g. `-metadata comment_project="TEST PROJECT"`), `ffmpeg` writes them as user comments in the MXF file. This requires at least FFmpeg 4.2 and works for the `mxf` and `mxf_opatom` formats, but not for `mxf_d10` (see [this Stack Overflow answer](https://stackoverflow.com/questions/69185798/how-can-i-add-custom-metadata-to-an-mxf-using-ffmpeg)).

Example Command

```console
ffmpeg -i input.mp4 -metadata comment_project="Test Project" -metadata comment_artist="Artist" \
            -metadata material_package_name="Test Clip" -f mxf output.mxf
```

### MP4/MOV

By default, MP4 and MOV only support a limited set of standard metadata fields:

`title`, `artist`, `album`, `genre`, `year`, `comment`, `copyright`, `encoder`, `track`, `album_artist`, `composer`, `description`, `creation_time` and `publisher`.

To add custom metadata keys, use `-movflags use_metadata_tags`. This writes your custom fields into the `mdta` atom, which `ffmpeg`, `ffprobe` and OpenRV can read, but most standard players (like QuickTime) ignore.

```console
ffmpeg -i input.mp4 -movflags use_metadata_tags \
    -metadata my_custom_key="my value" -c copy output.mp4
```

The flag also works when transcoding: use encoder options such as `-crf 22` in place of `-c copy`.

## Common metadata values for VFX

Below are suggestions for common metadata fields:

| Field | Type | Description |
| ---- | ---- | ---- |
| first_frame, last_frame | int | Encoding to movie files typically loses the start frame, making it hard to identify which frame you are looking at. Timecode can also do this, though sometimes you need both. See [Editorial Workflow](EditorialWorkflow.html) |
| source_filename | string | Something to track where the encoded media came from. |
| source_id | string | Unique ID from the vendor creating the content. For example, a content address: [https://proto.school/content-addressing/04](https://proto.school/content-addressing/04) |
| source_frame_rate | string (rational) | If you are reviewing a proxy, but still want to remap back to the source frame, knowing the source frame rate is required. Useful for high-frame-rate media, e.g. 120 fps. Written as a rational, e.g. `24`, `120` or `60000/1001`, so rates such as 59.94 are exact. |
| image_active_area | xMin, yMin, xMax, yMax | The bounding box of the picture within the image. Used when the image is a re-processed version of the source frame, e.g. a 2.35 aspect ratio picture padded to HD (perhaps with timecode burned in). It lets annotations be defined relative to the source frame and overlaid correctly. |
| watermarking | string | The type of watermarking applied, e.g. invisible or burn-in. |
| slate_length | int | Slate length (0 if no slate). |
| display_type | enum | Stereo left/right, Stereo top/bottom, Long/Lat VR mono, or Long/Lat VR Stereo top/bottom. Note: this should be based on existing standards, e.g. [https://github.com/google/spatial-media/tree/master/spatialmedia](https://github.com/google/spatial-media/tree/master/spatialmedia) |
| task | string | Task name, if known. |
| date_authored | string | The latest date of the original authored content. It is carried through any transcoding, so the transcoded file's timestamp is not used. |
| colorInteropID | string | Currently used mainly for EXR files, but intended for use elsewhere. See [ColorInterOP](https://github.com/AcademySoftwareFoundation/ColorInterop/blob/main/Recommendations/04_OpenEXRFiles/OpenEXRFiles.md) |

These fields were originally defined in the [Playback and Review Standards documentation](https://lf-aswf.atlassian.net/wiki/spaces/PRWG/pages/11274595/Playback+and+Review+Standards).
