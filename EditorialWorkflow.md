---
layout: default
title: Adding Timecode and Editorial Workflow
nav_order: 6
parent: Encoding Overview
---

<style>
.compare th, .compare td {
    padding: 2px 2px !important;
    border: 0px solid #e9ebec !important;
}
</style>

# Timecode and Editorial Workflow

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

{: .highlight }
> **In short:** give media for editorial a start timecode with `-timecode`, usually derived from the start frame
> (frame 1001 at 24 fps is `00:00:41:17`), and for camera proxies a reel name with
> `-metadata:s:v:0 reel_name=...`. For Avid, deliver DNxHD/DNxHR in MXF, and agree OpAtom or Op1a with editorial; see
> [AVID Media Composer Workflows](#avid-media-composer-workflows).

When delivering media to editorial, it's useful to attach a start timecode value to the media.

This can be done with the `-timecode` flag, for example:

```console
ffmpeg -framerate 24 -start_number <STARTFRAME> -i inputfile.%04d.png \
        -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1" \
        -frames:v 100 -c:v libx264 -preset slow -pix_fmt yuv420p \
        -timecode <STARTFRAMETIMECODE> outputfile.mp4
```

There are three approaches for what to use for the timecode:

1. [Convert the start frame number](#start-frame-as-timecode) to the related timecode.
2. Use the timecode from the [original plate](#start-frame-as-original-plate-timecode).
3. A fixed timecode for all deliverables (the same as 2, but constant).

### Start Frame as Timecode

It's extremely common to use a start frame of 1001 for a shot at the beginning of production, rather than frame 0. The main reasons are:

1. Frames are automatically padded to 4 digits (which is really common for VFX work).
2. If you do need to add additional frames to the head of the shot, for example because editorial requests it, there is plenty of room without having to move animation (which can be problematic if multiple departments are involved).
3. It's easy for simulation to have pre-roll time without going into negative frames.

It's also common for VFX shows to deliver handles on the animation, e.g. if 8 frames of handle are expected to be provided to the VFX provider, then the first frame of animation would be frame 1009. Similarly, it's common to have a slate as the first frame: if frame 1001 is the first frame of the handles, 1000 is the slate.

By remapping the frame number to a timecode number, e.g. frame 1001 to 00:00:41:17, if the editor later decided that the first frame of the delivery was going to be 1009 (i.e. TC 00:00:42:01) you would have an issue if the clip had no timecode, since there would be some versions of the clip where the frame number is 1001, and some that are 1009 (which is why burn-in frame numbers are so important). With the timecode added, you can automate the process: different versions of the clip (start frame 1001 or 1009) drop in and conform correctly.

Convert the frame number to timecode with OTIO:

```python
import opentimelineio as otio
start_frame = 1001
frame_rate = 24.0
timecode = otio.opentime.RationalTime(start_frame, rate=frame_rate).to_timecode()
```

### Start Frame as Original Plate Timecode

In another scenario, the client delivers a single clip that your facility adds media to. For a similar reason, the media you return should carry the same timecode as the delivered media.

This has a similar conform benefit (you can add or remove frames and the conform will do the right thing), but it needs *a lot* more tracking: if frames are trimmed off the beginning, you must calculate the new timecode. Multiple plates are equally problematic, since you must track which clip is the baseline in terms of timecode and make sure any deliveries for the shot are appropriately using that timecode.

## Reel Name

Tracking timecode for dailies may be too complex, but it is very useful for proxies of source camera files. Timecode alone is not enough, though: you also need the reel name, which typically maps closely to the original camera filename.

For QuickTime, define the reel name with the `-metadata:s:v:0` flag:

```console
ffmpeg -f lavfi -i testsrc -t 1 -timecode 01:00:00:00 -metadata:s:v:0 reel_name=ABCD123 OUTPUT.mov
```

For an Op1a MXF file, use the `-metadata` flag:

```console
ffmpeg -f lavfi -i testsrc -t 1 -timecode 01:00:00:00 -metadata reel_name=ABCD123 OUTPUT.mxf
```

However, applications do not consistently support reel name metadata:

<table>
  <tr>
   <td>
   </td>
   <td>Resolve
   </td>
   <td>Avid MC
   </td>
   <td>Premiere
   </td>
   <td>Hiero
   </td>
  </tr>
  <tr>
   <td>QuickTime -metadata:s:v:0 reel_name=xxx
   </td>
   <td>x
   </td>
   <td>
   </td>
   <td>x
   </td>
   <td>
   </td>
  </tr>
  <tr>
   <td>MXF -metadata reel_name=xxx
   </td>
   <td>x
   </td>
   <td>X (when linked)
   </td>
   <td>x
   </td>
   <td>
   </td>
  </tr>
  <tr>
   <td>MXF -metadata:s:v:0 reel_name=xxx
   </td>
   <td>
   </td>
   <td>
   </td>
   <td>
   </td>
   <td>
   </td>
  </tr>
  <tr>
   <td>AAF (see below)
   </td>
   <td>
   </td>
   <td>x
   </td>
   <td>
   </td>
   <td>
   </td>
  </tr>
</table>

For Resolve to import the reel name, change how the reel name is defined in the project settings (see below). This can be done after the media has been added to the media pool.

![Resolve Project Settings](sourceimages/ResolveProjectSettings.png)

Media Composer is much more flexible if you wrap the MXF file in an AAF (see below).

For examples of the conform workflow, see: [VFX Subclipping relink](https://www.youtube.com/watch?app=desktop&v=gbReqyofLLE).

## AVID Media Composer Workflows

Whether to create Op1a or OpAtom depends on your Media Composer version. Newer versions tend to prefer OpAtom, but check with your editor.
For details on creating MXF files, see [OpAtom](EncodeDNXHD.html#op-atom-mxf) and [Op1a](EncodeDNXHD.html#op1a-mxf).

The decision also depends on whether a single file should contain the audio, and whether you also want AAF files (see below).

If Avid imports a media file with no timecode, it will default to 01:00:00:00.
For this reason, use one of the timecode approaches above, and confirm with editorial which they prefer.

[OpAtom](EncodeDNXHD.html#op-atom-mxf) files are not imported directly into Avid. Instead, copy them into the `/Users/Shared/AvidMediaComposer/Avid MediaFiles/MXF/{NUMBER}` folder (for example `/Users/Shared/AvidMediaComposer/Avid MediaFiles/MXF/2`) on macOS or `C:\Avid MediaFiles\MXF\{NUMBER}` on Windows. You can use a higher number, but Media Composer also scans existing folders. Media Composer scans for new files and creates (or updates) an `msmMMOB.mdb` file, a database of the files' MOB IDs. Drag this into an Avid bin to import the new files.

There is also an associated folder, `/Users/Shared/AvidMediaComposer/Avid MediaFiles/UME/{NUMBER}`, that can take [Op1a](EncodeDNXHD.html#op1a-mxf) files. However, in recent testing (version 2023.8.2.58057.0), the metadata was not reliably imported.

## AAF Creation

If you are tightly integrating your pipeline into an Avid workflow, you should check out [pyaaf2](https://github.com/markreidvfx/pyaaf2). In particular the [Embedding footage example](https://pyaaf.readthedocs.io/en/latest/quickstart.html#embedding-footage) which lets you specify the tape name, and the [OTIO To Multi AAF Transcode example](https://github.com/markreidvfx/otio_to_multi_aaf_alab_example) which uses OTIO and pyaaf2 to create an AAF file from an OTIO file, showing a fully conformed AAF.

Ideally, an AAF should reference MXF files (like the example above), so Avid imports it without transcoding.

A simple example is to convert all your clips to raw DNxHD files:

```console
ffmpeg -y -i <INPUTFILE> -pix_fmt yuv422p \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=bt709" \
      -c:v dnxhd -profile:v dnxhr_sq \
      -metadata project="MY PROJECT" \
      -metadata material_package_name=$clip  -timecode 01:00:20:00 \
      $clip.dnxhd
```

and then to wrap these resulting files in an AAF with:

```python
import aaf2
import os, sys

for filename in sys.argv[1:]:
  if "dnxhd" not in filename:
    print("Skipping file:", filename)
    continue

  outputfilename = filename.replace(".dnxhd", ".aaf")
  clipname = filename.replace(".dnxhd", "")

  with aaf2.open(outputfilename, 'w') as f:

    # objects are create with a factory
    # on the AAFFile Object
    mob = f.create.MasterMob(clipname)
    mob.comments["Shot"] = clipname
    mob.comments["Scene"] = "mk"

    # add the mob to the file
    f.content.mobs.append(mob)

    edit_rate = 24

    # lets also create a tape so we can add timecode (optional)
    tape_mob = f.create.SourceMob()
    f.content.mobs.append(tape_mob)

    timecode_rate = 24
    start_time = timecode_rate * 60 * 60 # 1 hour
    tape_name = "Demo Tape"

    # add tape slots to tape mob
    tape_mob.create_tape_slots(tape_name, edit_rate,
                               timecode_rate, media_kind='picture')

    # create sourceclip that references timecode
    tape_clip = tape_mob.create_source_clip(1, start_time)

    # now finally import the generated media
    mob.import_dnxhd_essence(filename, edit_rate, tape_clip)
    # mob.import_audio_essence("sample.wav", edit_rate) #Modify if you have audio too.
```

In this simplistic example, we overwrite the Shot and Scene metadata columns, which should then show up in the bin when the resulting AAF files are dragged into it. For a more complex version of this see: [aaf_embed_media_tool](https://github.com/markreidvfx/pyaaf2/blob/main/examples/aaf_embed_media_tool.py).

## See Also

* [Adding Metadata](EncodingMetadata.html): shot, version and other metadata in MOV, MXF and MKV.
* [Feature Turnover Guide](https://www.evanschiff.com/articles/feature-turnover-guide-vfx/)
