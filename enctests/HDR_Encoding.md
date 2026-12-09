---
layout: default
nav_order: 5.5
title: HDR Encoding
description: "Encoding HDR review movies with FFmpeg: PQ10, HDR10 and HLG commands, OCIO display transforms, chroma siting, and mastering display metadata."
parent: Encoding Overview
---

# HDR Encoding

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

There are a lot of competing standards for [HDR](https://www.lightillusion.com/what_is_hdr.html). This page covers only two, because they are relatively simple (no dynamic metadata) and carry no format licensing fees, unlike Dolby Vision. The codec may still need a patent license: HEVC and H.264 do, AV1 and VP9 do not.

1. [HLG](https://en.wikipedia.org/wiki/Hybrid_log%E2%80%93gamma) encoding, developed by NHK and the BBC.  
2. [HDR10](https://en.wikipedia.org/wiki/HDR10)/PQ10 which uses the [PQ EOTF](https://en.wikipedia.org/wiki/Perceptual_quantizer).

{:.note }  
For VFX/Animation review we recommend PQ10 (HDR10 without the mastering display and content light level metadata). Master to a known peak luminance such as 1000 nits and configure OCIO to match it, rather than relying on the monitor to tone map, at least for internal review. This also leaves you free to use most codecs that support 10-bit or higher, with the [PQ10 encoding](#pq10-ffmpeg-h265-encoding) approach.

## HDR10

HDR10 is defined as having:

* Transfer Function PQ  
* Bit depth: 10-bit  
* Color Primaries: BT.2020  
* Static Metadata SMPTE ST-2086 \- (See below).

Unlike HLG it is not backwards compatible with older SDR displays. The static metadata gives the display hints on how to adjust the media, however, since it's the same for the entire duration of the content, a dark scene followed by a bright one may be tone mapped poorly. Formats with dynamic metadata, such as Dolby Vision and HDR10+, address these issues.

However, since we are typically talking about VFX review for individual shots, this format should be OK.

### PQ EOTF

Instead of a gamma curve, the Perceptual Quantizer (PQ), standardized as [SMPTE ST 2084](https://en.wikipedia.org/wiki/Perceptual_quantizer), represents absolute luminance from 0 to 10000 nits. It still uses a power function to give more detail in the lower range. Office monitors are often in the 250-350 nit range.

In practice most HDR monitors are more likely to be in the 1000-2000 nit range, and even there they often try to limit the percentage of the overall screen that is full brightness. This is done to manage power consumption and heat.

### Choosing the OCIO display transform {#ocio-display-transform}

We take advantage of ACES, through OCIO, to convert the scene-referred EXRs to the PQ display space. With FFmpeg 8.1 or later, built with OCIO support (see [FFmpeg OCIO Filter](../FfmpegOcio.html)), the `ocio` filter does this inside `ffmpeg`, so the EXRs can be read directly with no intermediate files. The examples below all start this way; if your FFmpeg has no `ocio` filter, each section ends with the same display transform written to PNG files by `oiiotool` (those examples also resize to 1920x1014), and an encode made from them.

The filter takes three choices, and the second and third also determine what you should put in the HDR metadata (see [Master Display](#master-display) and [Max-CLL/Max-FALL](#max-cllmaxfall)):

| OCIO parameter | What it does | Link to the metadata |
| :--- | :--- | :--- |
| `input=ACES2065-1` | The colorspace of the source EXRs, or whatever your source imagery is using, such as ACEScg. | None. |
| `display=Rec.2100-PQ - Display` | The encoding of the output: Rec.2100 primaries with the PQ transfer function. Use `Rec.2100-HLG - Display` for [HLG](#hlg). | Determines the tags to set with `setparams`: `color_primaries=bt2020` and `color_trc=smpte2084` (`arib-std-b67` for HLG). The `ocio` filter sets no tags itself. |
| `view=ACES 2.0 - HDR 1000 nits (P3 D65)` | The view transform, which tone maps the scene to the peak luminance and gamut of the display you are mastering for: here 1000 nits, limited to P3. The examples use the ACES 2.0 config `studio-config-v4.0.0_aces-v2.0_ocio-v2.5` (OCIO 2.5 or later), which also has 500, 2000 and 4000 nit views. | The peak is your mastering display's peak luminance, so it is the maximum in `master-display` (`L(10000000,1)` is 1000 nits) and the upper bound for `max-cll`. The gamut is P3, which is what the [Master Display](#master-display) example lists. |

#### Setups for a P3 monitor {#ocio-setups}

HDR10, PQ10 and HLG all specify BT.2020 primaries, so the file is encoded and tagged as BT.2020. (A P3-D65 tag does exist, `smpte432`, code point 12 in H.273, and MP4 and MOV can carry it, but a P3-tagged PQ file is not HDR10, and many TVs and players expect BT.2020.) But almost every HDR mastering monitor covers P3 at most, not the full BT.2020 gamut, so we limit the colors *inside* that BT.2020 container to P3. A P3 limited view does exactly that. A BT.2020 limited view leaves colors outside P3, which a P3 monitor then clips or gamut maps in its own way, so the review no longer matches what was approved. Use the Rec.2020 views only if your monitor really covers more than P3, which is rare.

View names differ between configs, so pin the config and, if you use your own, list its views first. The configs built into OCIO come in two families, ACES 2.0 and ACES 1.3. Older configs still load in newer versions of OCIO: the ACES 1.3 configs are all still built into OCIO 2.5.

| Config | P3 limited PQ setup |
| :--- | :--- |
| ACES 2.0 (`studio-config-v4.0.0_aces-v2.0_ocio-v2.5`, OCIO 2.5 or later), as in the examples | `display=Rec.2100-PQ - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65)` in one filter. For HLG, the same view on `Rec.2100-HLG - Display`. |
| ACES 1.3 (e.g. `studio-config-v1.0.0_aces-v1.3_ocio-v2.1`, OCIO 2.1 or later) | The `P3 lim` views exist only on `ST2084-P3-D65 - Display`, which writes P3 primaries, so convert its output into the BT.2020 container with a second `ocio` filter (below). This config has no P3 limited HLG view. |

With an ACES 1.3 config, the P3 version of the filter is:

```console
-vf "ocio=input=ACES2065-1:display=ST2084-P3-D65 - Display:view=ACES 1.1 - HDR Video (1000 nits & P3 lim):format=rgb48,ocio=input=ST2084-P3-D65 - Display:output=Rec.2100-PQ - Display:format=rgb48,zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084"
```

On FFmpeg 8.1 and 9.0.x this chain needs an extra `format=` filter after each `ocio` filter, whichever format you use (see the note below). Do not pair the `P3 lim` view with `Rec.2100-PQ - Display`: that combination does not exist in these configs, and both `oiiotool` and the `ocio` filter reject it.

Measured with saturated ACES patches, by whether the output falls outside P3 (OCIO 2.5.1, FFmpeg 8.1, 9.0.2 and 9.1):

| Config and view | Colors outside P3 |
| :--- | :--- |
| ACES 2.0, `Rec.2100-PQ`, `HDR 1000 nits (P3 D65)` | No |
| ACES 1.3, `ST2084-P3-D65`, `1000 nits & P3 lim`, then converted to `Rec.2100-PQ` | No |
| ACES 2.0, `Rec.2100-PQ`, `HDR 1000 nits (Rec.2020)` | Yes (12 of 16 patches) |
| ACES 1.3, `Rec.2100-PQ`, `1000 nits & Rec.2020 lim` | Yes (13 of 16 patches) |

For PQ10, which carries no metadata, the view is simply what you tell the reviewers the content was mastered for: pick the one that matches the monitor, as the display will not tone map it for you. The rest of the filter chain is the same for every example here:

| Filter | What it does |
| :--- | :--- |
| `ocio=...:format=rgb48` | Keep the OCIO output as 16-bit RGB, so there is precision to spare for a 10-bit encode. |
| `zscale=matrix=2020_ncl:range=limited:filter=lanczos` | Convert to limited range BT.2020 Y'CbCr; see [FFmpeg zscale Filter](../EncodeZscale.html). |
| `setparams=color_primaries=bt2020:color_trc=smpte2084` | Tag the frames, as the OCIO filter does not. |

{: .note }
**FFmpeg 8.1 and 9.0.x:** add a `format=rgb48le` filter after each `ocio` filter, e.g.
`ocio=...:format=rgb48,format=rgb48le,zscale=...`. Without it, `ffmpeg` crashes (segmentation fault) when `zscale`
follows the `ocio` filter, and in the [two-filter ACES 1.3 chain](#ocio-setups) the second `ocio` filter fails with
"Bit-depth mismatch" first. The commands on this page are written for 9.1, which does not need it; the extra filter
changes nothing in the output (9.1 gives identical pixels with and without it). Tested on 8.1, 9.0.2 and 9.1; see
also [FFmpeg OCIO Filter](../FfmpegOcio.html).

If you also need to resize, do it before the `ocio` filter, which is the slow part, using `zscale` since `scale` clamps scene-linear values; see [Resizing before or after the OCIO filter](../FfmpegOcio.html#filter-order-resizing-before-or-after-the-ocio-filter).

### PQ10 FFmpeg H265 encoding

PQ10 is a simplified HDR format: HDR10 without the metadata. It uses the [PQ EOTF](https://en.wikipedia.org/wiki/Perceptual_quantizer) (SMPTE ST 2084), and is about as easy to create as HLG, but there are different reasons for choosing each.

```console
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
ffmpeg -framerate 24 -start_number 6700 -i sparks2/SPARKS_ACES_%05d.exr \
    -c:v libx265 -tag:v hvc1 \
    -vf "ocio=input=ACES2065-1:display=Rec.2100-PQ - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65):format=rgb48,zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    -color_range tv -color_trc smpte2084 -color_primaries bt2020 -colorspace bt2020nc \
    -pix_fmt yuv444p10le \
    sparks2_pq1000_444.mov
```

| :---- | :---- |
| `-c:v libx265` | Use the `libx265` encoder |
| `-tag:v hvc1` | Tag the file to enable playback with QuickTime Player |
| `-vf "ocio=...,zscale=...,setparams=..."` | Apply the display transform, convert the full range RGB to limited range Y'CbCr with the BT.2020 non-constant luminance matrix, and tag the frames with the BT.2020 primaries and PQ transfer function (see [Choosing the OCIO display transform](#ocio-display-transform)). From FFmpeg 7.1 the `-color_primaries` and `-color_trc` flags are ignored, so `setparams` is what tags the file. |
| `-color_range tv` | Set the output range to tv (limited). |
| `-color_trc smpte2084` | smpte2084 is the PQ reference EOTF |
| `-color_primaries bt2020` | Use the BT.2020 color primaries |
| `-colorspace bt2020nc` | Tag the Y'CbCr as BT.2020 non-constant luminance. |
| `-pix_fmt yuv444p10le` | Y'CbCr 4:4:4; 4:2:2 is often fine too. |

This is often sufficient, particularly with ACES view transforms that match the review monitor's maximum luminance (e.g. the 1000 nit views). Whether HDR10 metadata would add anything is covered in the note under [PQ 422 FFmpeg H265 encoding](#pq-422-ffmpeg-h265-encoding).

This also works for other codecs such as H.264, VP9, ProRes, AV1 and OpenAPV, but change or remove the `-tag:v` flag.

### PQ10 4:2:0 and chroma siting

4:2:0 is where chroma siting matters most. BT.2020 defines its 4:2:0 chroma as co-sited with the top-left luma sample (`topleft`), whereas H.264/HEVC readers assume `left` when nothing is signaled, and `scale` always centers the chroma. For HDR10 HEVC 4:2:0 you should therefore ask `zscale` for `chromal=topleft`, which both places the chroma and labels the frames so that `libx265` writes the matching chroma location (type 2) into the stream. 4:2:2 does not need this: horizontally it is co-sited either way, so leave `chromal` at its default. Only HEVC players have been checked; macOS reads an H.264 `topleft` tag as centered, and AV1 has not been verified, so for those see the [Chroma Siting](../ChromaSiting.html) page first. The measurements, what the specifications say, and how to check a player are on the [Chroma Siting](../ChromaSiting.html) page.

```console
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
ffmpeg -framerate 24 -start_number 6700 -i sparks2/SPARKS_ACES_%05d.exr \
    -c:v libx265 -tag:v hvc1 \
    -vf "ocio=input=ACES2065-1:display=Rec.2100-PQ - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65):format=rgb48,zscale=matrix=2020_ncl:range=limited:chromal=topleft:filter=lanczos,format=yuv420p10le,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    sparks2_pq1000_420.mov
```

| --- | --- |
| `-vf "ocio=...:format=rgb48"` | Apply the display transform to the EXRs (see [Choosing the OCIO display transform](#ocio-display-transform)). |
| `zscale=...:chromal=topleft` | Convert to limited range BT.2020 Y'CbCr, siting the chroma co-sited with the top-left luma sample and labeling the frames `topleft`. |
| `format=yuv420p10le` | Subsample to 10-bit 4:2:0 here, after `zscale`, so the siting is applied by `zscale` rather than by a second conversion. |
| `setparams=...` | Tag the BT.2020 primaries and PQ transfer function. |

Check the result with `ffprobe -show_entries stream=chroma_location`, which should say `topleft` (measured on FFmpeg 6.1.6, 8.1, 9.0.2 and 9.1 with `libx265`). Be aware that some players ignore the tag and treat the file as `left`; see [Checking a player by eye](../ChromaSiting.html#checking-a-player). If you are delivering to a specification that asks for `left` (for example, most streaming services), leave `chromal` out.

### PQ10 without the OCIO filter

If your FFmpeg has no `ocio` filter, convert the EXRs to 16-bit PNG files first with `oiiotool`, which applies the same display transform, and encode those. Converting to PQ 1000 nits:

```console
# Assuming we are using OCIO 2.5 or higher
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
oiiotool -v --framepadding 5 --frames 6700-6899 sparks2/SPARKS_ACES_#.exr\
     --iscolorspace "ACES2065-1" --resize 1920x1014 \
       --ociodisplay "Rec.2100-PQ - Display" "ACES 2.0 - HDR 1000 nits (P3 D65)" \
       -d uint16 -o sparks2_pq1000/sparks2_pq1000.#.png
```

| --- | --- |
| `--iscolorspace "ACES2065-1"` | Set the input colorspace to ACES2065-1 (or whatever your source imagery uses, such as ACEScg) |
| `--ociodisplay "Rec.2100-PQ - Display" "ACES 2.0 - HDR 1000 nits (P3 D65)"` | The same display and view as the `ocio` filter above: a Rec.2100-PQ display at 1000 nits, with the gamut limited to P3. With an ACES 1.3 config, see [Setups for a P3 monitor](#ocio-setups). |
| `-d uint16` | Write 16-bit files, so FFmpeg gets full precision for a 10-bit (or higher) encode. |

<!---
name: test_pq10
sources: 
- sourceimages/smptehdbars_10.dpx.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt2020nc
     # Limits (10-bit code values): just above the zscale result for this command on the SMPTE HD bars: p99 3, mean 0.41 on FFmpeg 6.1.6 to 9.1; p99 3, mean 0.95 on an older 6.0 build (2026-12-09). The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 4
     - assert: less
       value: mean_error_10bit
       less: 1.1
     - assert: stringmatch
       value: color_primaries
       string: bt2020
     - assert: stringmatch
       value: color_transfer
       string: smpte2084
-->
```console
ffmpeg  \
    -framerate 24 -start_number 6700 -i sparks2_pq1000/sparks2_pq1000.%05d.png   \
    -c:v libx265   \
    -vf "zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
 -tag:v hvc1  \
    -color_range tv   -color_trc smpte2084   -color_primaries bt2020   -colorspace bt2020nc  \
    -pix_fmt yuv444p10le \
    sparks2_pq1000_444.mov
```

| :---- | :---- |
| `-c:v libx265` | Use the `libx265` encoder |
| `-tag:v hvc1` | Tag the file to enable playback with QuickTime Player |
| `-vf "zscale=matrix=2020_ncl:`<br>`range=limited:filter=lanczos,`<br>`setparams=color_primaries=bt2020:`<br>`color_trc=smpte2084"` | Convert the full range RGB to limited range Y'CbCr with the BT.2020 non-constant luminance matrix, and tag the frames with the BT.2020 primaries and PQ transfer function. From FFmpeg 7.1 the `-color_primaries` and `-color_trc` flags are ignored, so `setparams` is what tags the file; see [FFmpeg zscale Filter](../EncodeZscale.html). |
| `-color_range tv` | Set the output range to tv (limited). |
| `-color_trc smpte2084` | smpte2084 is the PQ reference EOTF |
| `-color_primaries bt2020` | Use the BT.2020 color primaries |
| `-colorspace bt2020nc` | Tag the Y'CbCr as BT.2020 non-constant luminance. |
| `-pix_fmt yuv444p10le` | Y'CbCr 4:4:4; 4:2:2 is often fine too. |

### PQ 422 FFmpeg H265 encoding

The [PQ10](#pq10-ffmpeg-h265-encoding) encode at 4:2:2:

```console
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
ffmpeg -framerate 24 -start_number 6700 -i sparks2/SPARKS_ACES_%05d.exr \
    -c:v libx265 \
    -vf "ocio=input=ACES2065-1:display=Rec.2100-PQ - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65):format=rgb48,zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    -color_range tv -color_trc smpte2084 -color_primaries bt2020 -colorspace bt2020nc \
    -pix_fmt yuv422p10le -tag:v hvc1 \
    sparks2_pq1000_422.mov
```

Without the `ocio` filter, use the PNG command in [PQ10 without the OCIO filter](#pq10-without-the-ocio-filter) with
`-pix_fmt yuv422p10le`.

x265's `hdr10-opt=1` (HDR10 optimization; older x265 versions call it `hdr-opt`, which still works) is left out:
x265 only applies it to 10-bit 4:2:0 with BT.2020 primaries and matrix and PQ transfer, and otherwise disables
it and prints a "Recommended Settings for HDR10-opt" error. Add it for 10-bit 4:2:0 HDR10 deliveries.

{: .note }
**Do you need the HDR metadata?** Not for internal review on a known display: when the OCIO view already limits
the picture to what the display shows (e.g. the `HDR 1000 nits (P3 D65)` view on a 1000 nit P3 monitor, or a Mac in
the HDR Video preset), PQ10 is enough.<br><br>
Add it when the file will be watched on displays you do not control, which tone map whatever they cannot show, and
make sure it is honest. Wrong metadata is worse than none: a 4000 nit peak copied onto 1000 nit content makes a
player compress the whole picture. See [What players do with the metadata](#player-behaviour).

### HDR10 metadata {#hdr10-metadata}

The static metadata is what separates HDR10 from PQ10. It has two parts, the [Master Display](#master-display)
(SMPTE ST 2086) and the content light level ([Max-CLL/Max-FALL](#max-cllmaxfall), CTA-861.3), and a file can hold
it in two places:

* **The container**: the `mdcv` and `clli` boxes in MOV/MP4, `MasteringMetadata` in Matroska and WebM, the MXF
  descriptor. This is what most players read, and it is the only place VP9 can hold it, and the only place we found for ProRes
  and DNxHR.
* **The bitstream**: an SEI message in H.264 and HEVC (see [T-REC-H.265-202407-S](https://www.itu.int/rec/T-REC-H.265-202407-S/en)),
  metadata OBUs in AV1, APV metadata. It survives extracting the elementary stream, and tools that don't copy
  the container metadata.

Write it in both: a player may read only one of them, and only the bitstream copy survives extracting the stream
or a tool that drops the container metadata. An FFmpeg `-c copy` remux (MP4 or MOV to MKV or WebM) keeps the
container copy too (tested on 6.1.6, 8.1 and 9.1). [Adding the metadata with FFmpeg](#mastering-display-option)
shows how.

#### Master Display {#master-display}

It is extremely rare to do the final color correction on a monitor that fully covers BT.2020; a P3 gamut is much more typical. The mastering display metadata describes the display the content was mastered on: its primaries, white point and luminance range.

FFmpeg's `-mastering_display` option (9.0 and later) and x265's [master-display](https://x265.readthedocs.io/en/stable/cli.html#cmdoption-master-display) parameter both take it in the same form. For a P3 mastering display at 1000 nits:

```console
G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)
```

This maps to:

```console
G( Gx, Gy )B( Bx, By )R( Rx, Ry )WP( Wx, Wy )L( max_luminance, min_luminance )
```

Where (Gx, Gy), (Bx, By) and (Rx, Ry) are the primaries, each multiplied by 50000, so for [P3](https://en.wikipedia.org/wiki/DCI-P3):

| | Rx | Ry | Gx | Gy | Bx | By |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Primary Colors | 0.680 | 0.320 | 0.265 | 0.690 | 0.150 | 0.060 |
| x 50000 | 34000 | 16000 | 13250 | 34500 | 7500 | 3000 |

The white point uses the same multiplication; it is typically D65 (0.3127, 0.3290), which gives WP(15635,16450).

Lastly, the luminance is defined as L(MAX\_NITS\*10000, MIN\_NITS\*10000), so a typical 1000 nit display is L(10000000,1). The maximum luminance is expected to be in the range 50000 to 100000000; other values, including 0, mean unknown. The minimum luminance is expected to be in the range 1 to 50000; other values, including 0, mean unknown.

For reference, the full BT.2020 display values are:

```console
G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,1)
```

Give the display you mastered on, not the container's primaries: the BT.2020 values only if you actually master on a BT.2020 display. P3 values tell the player that the content uses no colors outside P3, but players differ in what they do with that, so also limit the content itself to P3 (or less), as the P3 OCIO views do.

#### Max-CLL/Max-FALL {#max-cllmaxfall}

The content light level is two values, given to `-content_light` (or x265's [max-cll](https://x265.readthedocs.io/en/stable/cli.html#cmdoption-max-cll)) as `MaxCLL,MaxFALL`:

* Maximum content light level (MaxCLL) \- the light level of the brightest pixel in the entire video stream (in nits), where a pixel's light level is that of its brightest R, G or B component in linear light, not its luminance.  
* Maximum frame average light level (MaxFALL) \- the highest frame-average light level in the video stream (in nits): each pixel's light level (as for MaxCLL) is averaged over the frame, and the value is that of the brightest frame.

These are defined by CTA-861.3 (Consumer Technology Association, formerly CEA-861.3); the HEVC specification
([T-REC-H.265](https://www.itu.int/rec/T-REC-H.265-202407-S/en), D.3.35) repeats the definitions.

Tools such as DaVinci Resolve can calculate these values (see [this video](https://www.youtube.com/watch?v=1HJi_ZP079w)), but it's not uncommon to use "typical" values such as "1000,400": 1000 nit maximum, 400 nit for the brightest frame's average. If you really don't know, use 0,0 to mean unknown.

#### What players do with the metadata {#player-behaviour}

The metadata is a description, not an instruction, and what players do with it varies. In our Mac tests (details
below), metadata that matched the content changed nothing, metadata that overstated the peak compressed the whole
picture, and in the HDR Video preset no metadata had any effect. To keep the metadata from changing the picture:

1. Limit the content to what you can review, e.g. with an OCIO view to 1000 cd/m<sup>2</sup> and P3, in a
   BT.2020/PQ file (see [Choosing the OCIO display transform](#ocio-display-transform)).
2. Write metadata that matches it: the mastering display you limited to (P3-D65, `L(10000000,1)`), and the
   content's real MaxCLL/MaxFALL (or `0,0`). Do not overstate the peak: a player that uses it compresses the
   whole range to make room for highlights that are not there. Do not give BT.2020 mastering primaries for P3
   content either: a player can then shift colors that were already in range. Players disagree about what to
   assume with no metadata (1000 on the Mac, 10000 in libplacebo and mpv), so honest metadata is safer than none.
3. Review on a Mac in the HDR Video (P3-ST 2084) preset. On other players and on HDR TVs (with dynamic tone
   mapping off, e.g. HGIG), repeat the [tests](https://encode.taurich.org/tests/hdr-metadata-display/simple/index.html): a display that cannot reach the mastering peak has to compress
   something.

DaVinci Resolve 21 ignores the mastering display and content light level metadata in the files it imports. With
color management on, the clip point is set by the output display's peak (the peak brightness of the ST 2084
output preset, e.g. 1000, or a custom 1500), so files tagged 1000 and 4000 with the same pixels look the same.
Changing the preset's peak moves the clip point of both. When reviewing HDR10 in Resolve, set that peak to what
the file is meant for.

To test a player, start with the [simple test page](https://encode.taurich.org/tests/hdr-metadata-display/simple/index.html):
eight tests, one question each. All the test pages are on [HDR Display Tests](../tests/hdr-metadata-display/hdr-display-tests.html).

<details markdown="block">
  <summary>Measurements: test charts, and what a Mac and libplacebo did</summary>

Two scripts make the test charts:

* [`tests/hdr_metadata_simple.py`](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/tests/hdr_metadata_simple.py)
  makes a page of eight tests, one question each (does the player use the mastering peak, MaxCLL, the mastering
  primaries; where is SDR white; does honest metadata change anything; are colors inside P3 changed), with a
  reference rendered by libplacebo for comparison.
* [`tests/hdr_metadata_display_chart.py`](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/tests/hdr_metadata_display_chart.py)
  makes the [full set](https://encode.taurich.org/tests/hdr-metadata-display/index.html), including whether the player
  reads the HEVC SEI or the MP4 `mdcv`/`clli` boxes.

Both need FFmpeg 9.0 or later (`-mastering_display`, `-content_light`); the references also need libplacebo.
Serve the output folder over HTTP (e.g. `python3 -m http.server`) and open its `index.html`, and look at the
screen itself: tone mapping is often done after a screenshot is taken.

Results on a MacBook Pro (M2 Max, XDR screen), macOS 26.6, in Safari (the color tests also in Chrome):

| Display preset | SDR white | No metadata, or mastering 1000 | Mastering 4000 | Metadata used |
| :--- | :--- | :--- | :--- | :--- |
| Apple XDR Display (default), below full brightness | | steps visible to about 1500 cd/m<sup>2</sup> | | |
| Apple XDR Display (default), full brightness | PQ 160 | clips at 1000 | whole range compressed (steps visible to 3000) | mastering peak; MaxCLL and primaries ignored |
| HDR Video (P3-ST 2084) | PQ 100 | clips at 1000 | clips at 1000 | none |

* In the default preset the result depends on the brightness slider and on which window is active (it changed
  when the browser lost focus). Metadata only made a difference when it claimed more than the content holds:
  with honest metadata the picture was the same as with none.
* In the HDR Video preset (System Settings &rarr; Displays &rarr; Preset, on MacBook Pros with an XDR screen and
  the Pro Display XDR) PQ is shown at its true level up to 1000 cd/m<sup>2</sup>, and no metadata (mastering
  peak, MaxCLL, primaries, or none at all) changed the picture.
* Colors outside the screen's gamut are compressed, not clipped, in the video path, whatever the mastering
  primaries say; a PNG with the same colors is clipped.
* Colors at the very edge of P3 are not reproduced consistently. On the XDR screen (HDR Video preset), a 6%
  step in saturation at the P3 primaries was gone in a file tagged BT.2020 in Safari, Chrome and QuickTime.
* In the same colors tagged P3-D65 the step was visible at the edge in Safari and Chrome, but in QuickTime only 5%
  in from the edge. On two SDR monitors, where macOS has to fit P3 into a smaller gamut anyway, the step was visible in
  both files. How far inside P3 the XDR effect reaches has not been measured; colors a little inside P3 looked
  the same in every case. A P3-D65 PQ file helps in some players, but HDR10 specifies BT.2020 primaries, so keep
  BT.2020 for deliverables.
* libplacebo (FFmpeg's `libplacebo` filter, mpv) uses all of it: with no metadata it assumes 10000 cd/m<sup>2</sup>,
  it clips at the mastering peak, it prefers the mastering peak to MaxCLL, and it uses the mastering primaries to
  decide how much to compress color (with BT.2020 primaries it shifts colors inside P3). Its peak detection
  (`peak_detect`, on by default) replaces the metadata with a measured peak.

</details>

#### Adding the metadata with FFmpeg {#mastering-display-option}

FFmpeg 9.0 added two input options, `-mastering_display` and `-content_light`. Put them before `-i`. They attach the
metadata to the frames, so both the encoder and the muxer write it, and they take the values described above
for every codec. Before 9.0, the only way to add them from the command line was each encoder's own parameters (listed in the
[table below](#hdr-metadata-codecs)), which reach the bitstream but not the container.

With the `ocio` filter, add the two options to the [PQ 422](#pq-422-ffmpeg-h265-encoding) command, before the
`-i` of the EXR input. The metadata is passed through the `ocio`, `zscale` and `setparams` filters, and ends up in both
the MOV boxes and the HEVC SEI (tested on FFmpeg 9.0.2 and 9.1):

```console
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
ffmpeg -mastering_display "G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)" -content_light "1000,400" \
    -framerate 24 -start_number 6700 -i sparks2/SPARKS_ACES_%05d.exr \
    -c:v libx265 \
    -vf "ocio=input=ACES2065-1:display=Rec.2100-PQ - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65):format=rgb48,zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    -color_range tv -colorspace bt2020nc \
    -pix_fmt yuv422p10le -tag:v hvc1 \
    sparks2_pq1000_422.mov
```

They can go anywhere among that input's options (`-framerate`, `-start_number`); after its `-i`, FFmpeg rejects
them as output options.

The same encode from the PNG files made in [PQ10 without the OCIO filter](#pq10-without-the-ocio-filter), first
with the FFmpeg options and then with x265's own parameters. With FFmpeg 9.0 and later:

<!---
name: test_pq1000_mastering_display
requires:
  ffmpeg: ">=9.0"
sources: 
- sourceimages/smptehdbars_10.dpx.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt2020nc
     # Limits (10-bit code values): as test_pq1000, the same encode with the x265 parameters, FFmpeg 9.0.2 and 9.1, 2026-11-29.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 9
     - assert: less
       value: mean_error_10bit
       less: 2.0
     - assert: stringmatch
       value: color_primaries
       string: bt2020
     - assert: stringmatch
       value: color_transfer
       string: smpte2084
     - assert: stringmatch
       value: mastering_display
       string: G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)
     - assert: stringmatch
       value: content_light
       string: 1000,400
     - assert: stringmatch
       value: bitstream_mastering_display
       string: G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)
     - assert: stringmatch
       value: bitstream_content_light
       string: 1000,400
-->
```console
ffmpeg -mastering_display "G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)" -content_light "1000,400" \
    -framerate 24 -start_number 6700 -i sparks2_pq1000/sparks2_pq1000.%05d.png   \
    -c:v libx265   \
    -vf "zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    -color_range tv   -colorspace bt2020nc  \
    -pix_fmt yuv422p10le  -tag:v hvc1  \
    sparks2_pq1000_422.mov
```

With FFmpeg 8.x and earlier, through x265's parameters:

<!---
name: test_pq1000
sources: 
- sourceimages/smptehdbars_10.dpx.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt2020nc
     # Limits (10-bit code values): just above the zscale result for this command on the SMPTE HD bars: p99 2, mean 0.40 on FFmpeg 6.1.6 to 9.1; p99 3, mean 0.73 on an older 6.0 build (2026-12-09). The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 4
     - assert: less
       value: mean_error_10bit
       less: 0.85
     - assert: stringmatch
       value: color_primaries
       string: bt2020
     - assert: stringmatch
       value: color_transfer
       string: smpte2084
     # x265's own parameters reach the SEI but not the MOV mdcv/clli boxes (8.1, 9.0.2).
     - assert: stringmatch
       value: bitstream_mastering_display
       string: G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)
     - assert: stringmatch
       value: bitstream_content_light
       string: 1000,400
     - assert: stringmatch
       value: mastering_display
       string: none
-->
```console
ffmpeg  \
    -framerate 24 -start_number 6700 -i sparks2_pq1000/sparks2_pq1000.%05d.png   \
    -c:v libx265   \
    -vf "zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=smpte2084" \
    -color_range tv   -color_trc smpte2084   -color_primaries bt2020   -colorspace bt2020nc  \
    -pix_fmt yuv422p10le  -tag:v hvc1  \
    -x265-params "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:range=limited:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1):max-cll=1000,400" \
    sparks2_pq1000_422.mov
```

| | `-mastering_display`, `-content_light` | `-x265-params master-display=...:max-cll=...` |
| :--- | :--- | :--- |
| FFmpeg versions | 9.0 and later | All |
| Codecs | All of those below, with the same values | `libx265` only; x264 and SVT-AV1 have their own names, and SVT-AV1 its own units |
| In the bitstream (HEVC SEI) | Yes | Yes |
| In the container (MOV/MP4 `mdcv`/`clli`) | Yes | **No**: a player that reads only the boxes sees no metadata |

Tested on FFmpeg 8.1, 9.0.2 and 9.1. `colorprim`, `transfer`, `colormatrix` and `range` in the x265 parameters
are not needed, as `libx265` takes them from the frames, and they override the filter chain if they disagree
(see [x265 parameters](#x265-parameters)).

{: .note }
The examples use `libx265`, but from FFmpeg 9.0 `-mastering_display` and `-content_light` work the same with each
encoder in the table below: change `-c:v`, `-pix_fmt` and the tag for the codec, and leave the two options as they are. There is
no need for SVT-AV1's own units, or for `mkvmerge` with VP9.

#### Which codecs keep the metadata {#hdr-metadata-codecs}

What `-mastering_display` and `-content_light` write for each encoder (tested on FFmpeg 9.0.2 and 9.1 with
`enctests/test_configs/hdr_metadata_tests.yml`, which checks the values as well as their presence), and what you
had to do before 9.0:

| Encoder | Container | Bitstream | Before FFmpeg 9.0 |
| :--- | :--- | :--- | :--- |
| `libx265` | MP4, MOV, MKV: yes | yes | `-x265-params "master-display=...:max-cll=1000,400"`, same values; bitstream only |
| `libx264` | MP4: yes | yes | `-x264-params "mastering-display=...:cll=1000,400"`, same values; bitstream only |
| `libsvtav1` | MP4, MKV, WebM: yes | yes | `-svtav1-params "mastering-display=G(0.265,0.69)B(0.15,0.06)R(0.68,0.32)WP(0.3127,0.329)L(1000,0.0001):content-light=1000,400"`: chromaticities as 0-1 fractions and luminance in nits ([parameters](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/Parameters.md#2-av1-metadata)); bitstream only |
| `liboapv` (OpenAPV) | MP4: yes | yes | not checked |
| `libaom-av1` | MP4, WebM: yes | **no**: extracting the stream loses it | not checked |
| `hevc_videotoolbox` | MOV: yes | **no**: extracting the stream loses it | not checked |
| `libvpx-vp9` | WebM, MP4: yes | not part of the VP9 format | No way in FFmpeg; add it afterwards with [mkvmerge](https://mkvtoolnix.download/doc/mkvmerge.html) (see [VP9 HDR encoding](https://developers.google.com/media/vp9/hdr-encoding)) |
| `prores_ks`, `prores_videotoolbox` | MOV: yes | not checked (`trace_headers` cannot read it) | No way found |
| `dnxhd` (DNxHR) | MOV: yes. MXF: mastering display only, **no content light level** | not checked | No way found |
| `ffv1` | MKV: yes | not checked | not checked |

The encoders' own parameters were tested on 8.1, 9.0.2 and 9.1. To check a file, `ffprobe -show_entries
stream_side_data_list` lists what the container holds.

**Do not give the metadata twice with different values.** With both `-mastering_display` and an encoder's own
parameter, `-mastering_display` sets the container and the encoder's parameter sets the bitstream, so the two can
disagree (tested with x265, x264 and SVT-AV1). Use only the FFmpeg options, or make the values identical.

## HLG

[HLG](https://en.wikipedia.org/wiki/Hybrid_log%E2%80%93gamma), developed by NHK and the BBC, is designed to be backwards compatible with SDR (its curve follows the SDR curve at low levels), with an extension for higher intensities. Unlike PQ, which is absolute and goes up to 10000 nits, HLG is relative and has no fixed peak brightness: the display's peak sets the result, and BT.2100 uses 1000 nits as the nominal reference.

It is also designed to adapt to the surrounding room light levels, unlike PQ which is fixed. The downside is that this adaptation could affect the media in unexpected ways. For this reason, among others, we recommend PQ10.

### HLG OCIO display transform

As for PQ (see [Choosing the OCIO display transform](#ocio-display-transform)), the `ocio` filter converts the EXRs to the HLG display space inside `ffmpeg`, using the same 1000 nit P3 limited view on the `Rec.2100-HLG - Display`; the `oiiotool` version is under [HLG without the OCIO filter](#hlg-without-the-ocio-filter).

### HLG 444 FFmpeg encoding

```console
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
ffmpeg -framerate 24 -start_number 6700 -i sparks2/SPARKS_ACES_%05d.exr \
    -c:v libx265 -tag:v hvc1 \
    -vf "ocio=input=ACES2065-1:display=Rec.2100-HLG - Display:view=ACES 2.0 - HDR 1000 nits (P3 D65):format=rgb48,zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=arib-std-b67" \
    -color_range tv -color_trc arib-std-b67 -color_primaries bt2020 -colorspace bt2020nc \
    -pix_fmt yuv444p10le \
    sparks2_hlg_444.mov
```

#### Overall encode params

| --- | --- |
| `-c:v libx265` | Use the `libx265` encoder |
| `-tag:v hvc1` | Tag the file to enable playback with QuickTime Player |

#### Encode media definition

| --- | --- |
| `-color_range tv` | Set the output range to tv (limited). |
| `-color_trc arib-std-b67` | The transfer tag for HLG: the ARIB STD-B67 OETF (the display side is defined in BT.2100) |
| `-color_primaries bt2020` | Use the BT.2020 color primaries |
| `-colorspace bt2020nc` | Tag the Y'CbCr as BT.2020 non-constant luminance. |
| `-pix_fmt yuv444p10le` | Y'CbCr 4:4:4 10-bit output |

#### x265 parameters

HLG needs no `-x265-params`. Since FFmpeg 4.3, `libx265` adds the alternative transfer characteristics SEI that
says the transfer is HLG (what `atc-sei=18` asks for) by itself when the frames are tagged `arib-std-b67`. Do not
add `pic-struct=0`, which earlier versions of this page used: x265 then sets the VUI flag that promises a picture
timing SEI for every picture, but writes none (measured on 6.0 and 9.0.2). Progressive is the default without it.

The color tags come from the filter chain (`zscale` and `setparams`), which FFmpeg passes to `libx265`, so they are
not repeated in `-x265-params` (see [x265](https://x265.readthedocs.io/en/stable/cli.html)). Setting them there as
well overrides the filter chain on every version: with `transfer=bt2020-10`, the stream's VUI says bt2020-10 (14),
with an alternative transfer characteristics SEI saying HLG (18), on every version from 6.0 to 9.1. That pair is the
backwards compatible way to signal HLG, but it is not what the filter chain asked for. The decoder has always applied
the SEI, so the decoded frames say `arib-std-b67`, and FFmpeg writes that into the MOV `colr` atom (18), so the file
disagrees with itself. `ffprobe`'s stream-level report says `bt2020-10` up to 8.0 and `arib-std-b67` from 8.1, which reports
the `colr` atom rather than the VUI. See [HDR and -x265-params](../FFmpegChanges.html#hdr-and--x265-params).

### HLG without the OCIO filter

Without the `ocio` filter, write 16-bit PNG files with `oiiotool` and encode those:

```console
# Assuming we are using OCIO 2.5 or higher
export OCIO=ocio://studio-config-v4.0.0_aces-v2.0_ocio-v2.5
oiiotool -v --framepadding 5 --frames 6700-6899 sparks2/SPARKS_ACES_#.exr \
      --iscolorspace "ACES2065-1" --resize 1920x1014 \
      --ociodisplay "Rec.2100-HLG - Display" "ACES 2.0 - HDR 1000 nits (P3 D65)" -d uint16 -o sparks2_hlg/sparks2_hlg.#.png
```

| --- | --- |
| `--iscolorspace "ACES2065-1"` | Set the input colorspace, as for PQ. Without it, `oiiotool` reads the EXRs as the config's `scene_linear` (ACEScg). |
| `--ociodisplay "Rec.2100-HLG - Display" "ACES 2.0 - HDR 1000 nits (P3 D65)"` | The core colorspace conversion: a Rec.2100-HLG display at 1000 nits, with the gamut limited to P3. |
| `-d uint16` | Write 16-bit files |

<!---
name: test_hlg
sources: 
- sourceimages/smptehdbars_10.dpx.yml
comparisontest:
   - testtype: ycbcr
     matrix: bt2020nc
     # Limits (10-bit code values): just above the zscale result for this command on the SMPTE HD bars: p99 3, mean 0.41 on FFmpeg 6.1.6 to 9.1; p99 3, mean 0.95 on an older 6.0 build (2026-12-09). The same command with scale, or with no filter, fails white_error.
   - testtype: assertresults
     tests:
     - assert: between
       value: white_error_10bit
       between: [-1.5, 1.5]
     - assert: less
       value: p99_error_10bit
       less: 4
     - assert: less
       value: mean_error_10bit
       less: 1.1
     - assert: stringmatch
       value: color_primaries
       string: bt2020
     - assert: stringmatch
       value: color_transfer
       string: arib-std-b67
-->
```console
ffmpeg -framerate 24 -start_number 6700 -i sparks2_hlg/sparks2_hlg.%05d.png   \
    -c:v libx265  -tag:v hvc1  \
    -vf "zscale=matrix=2020_ncl:range=limited:filter=lanczos,setparams=color_primaries=bt2020:color_trc=arib-std-b67" \
    -color_range tv   -color_trc arib-std-b67   -color_primaries bt2020   -colorspace bt2020nc  \
    -pix_fmt yuv444p10le   \
    sparks2_hlg_444.mov
```

### cICP/mDCV/cLLI in PNG

PNG files can carry color parameters for video encoding. The [cICP](https://w3c.github.io/png/#cICP-chunk) chunk has the color primaries, transfer function and matrix coefficients based on the [ITU-T-H.273](https://w3c.github.io/png/#bib-itu-t-h.273) spec. FFmpeg reads the `cICP` chunk as the frame's color tags from 6.0 (6.0's `ffprobe` shows `unknown` at stream level, but the frames and encodes carry the tags); see [Sources without tags](../EncodeZscale.html#sources-without-tags).

Similarly for HDR, the mastering display color volume and the content light level can be stored in the [mDCV](https://w3c.github.io/png/#mDCV-chunk) and [cLLI](https://w3c.github.io/png/#cLLI-chunk) chunks. FFmpeg reads them from 8.0 (tested on 6.1.6, 7.0, 7.1.5, 8.0.1, 9.0.2 and 9.1; before that, the earlier draft names were read: `cLLi` from 7.0 and `mDCv` from 7.1), and an encode from such a PNG carries the metadata into the container with no extra options, as with `-mastering_display`.

Further Reading:

* [H.273 Specification.](https://www.itu.int/rec/T-REC-H.273-202107-I/en)  
* [St2084](https://pub.smpte.org/doc/st2084/20140816-pub/) \- SMPTE standard for PQ.  
* [What is HDR](https://www.lightillusion.com/what_is_hdr.html)  
* [Ultra HD Forum \- UHD Guidelines](https://ultrahdforum.org/wp-content/uploads/UHD-Guidelines-V2.4-Fall2020-1.pdf)  
* [High Dynamic Range Metadata for Apple Devices](https://developer.apple.com/av-foundation/High-Dynamic-Range-Metadata-for-Apple-Devices.pdf)  
* [BT.2100-3](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.2100-3-202502-I!!PDF-E.pdf)  
* [SMPTE ST 2086](https://pub.smpte.org/pub/st2086/st2086-2018.pdf) \- Specification of Mastering Display Color Volume  
* [HDR Color Bars \- BT.2111](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.2111-3-202505-I!!PDF-E.pdf)  
* [YouTube HDR Creators Guide](https://docs.google.com/document/u/1/d/1OHGOE4Ihv6SKazfiub_DP1lJbR9PdMMPOQYxPJQAES4/pub#h.3v06o2et6qxw)  
* [MovieLabs \- HDR/WCG Metadata encoding best practice](https://movielabs.com/md/practices/color/ManifestPractices_HDR_v1.0.pdf)  
* [Recommendations for Verifying HDR Subjective Testing Workflows](https://arxiv.org/pdf/2305.11858)
* [ITU-T Rec.H Sup.19 \- Usage of video signal code points](https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-H.Sup19-201910-S!!PDF-E&type=items)

Thanks to Zach Lewis, Doug Walker, Michael De Caria and Vibhoothi for their help in creating this document.  
