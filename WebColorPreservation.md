---
layout: default
title: Color Metadata and Web Color Preservation
description: "How browsers interpret the color primaries and transfer function tags in a movie, and which tags to use for web review."
nav_order: 4
parent: Encoding Overview
---

<style>
.compare th, .compare td {
    padding: 2px 2px !important;
    border: 0px solid #e9ebec !important;
}
</style>

# Color Metadata and Web Color Preservation

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

{: .highlight }
> **In short:** for web review, tag the file as BT.709 primaries, BT.709 matrix, limited range and the sRGB transfer
> function (`iec61966-2-1`). Set primaries and transfer with `setparams` in the filter chain, as in the
> [Encoding Cheatsheet](Quickstart.html), because from FFmpeg 7.1 `-color_primaries` and `-color_trc` are ignored.
> Browsers do not support a gamma of 2.4 (BT.1886), and H.273 has no code for a pure 2.4 power curve; see the
> [Summary](#summary).

Metadata flags tell the player what color space the media is in, so it can interpret it correctly for playback. We recommend adding the tags, particularly for review in a web browser, but there are many gotchas.

The tags are CICP (coding-independent code points), defined in [ITU-T H.273](https://www.itu.int/rec/T-REC-H.273) (also published as [ISO/IEC 23091-2](https://www.iso.org/standard/73412.html)). The numbers below are part of the definition. MP4 stores them in a `colr` box of type `nclx`, and QuickTime MOV in a `colr` atom of type `nclc`, which has no range flag. H.264 and HEVC also carry them in the stream, in the video usability information (VUI), and PNG in the `cICP` chunk.

You can read the metadata using [mp4box.js](https://gpac.github.io/mp4box.js/test/filereader.html) which is a visual browser of the MP4 metadata, and look at moov/trak/mdia/minf/stbl/stsd/avc1/colr property.

NOTE: These tags describe the file, to guide how it is decoded; setting a tag should not change the pixels. That is no longer true of the command-line flags: from FFmpeg 7.1, `-colorspace` and `-color_range` also convert the image, so set the tags with `setparams`. See [FFmpeg Version Changes](FFmpegChanges.html).

There are four possible tags that you can apply to movies:

* <a href='#transfer-function-tests-color_trc-flag'>color_trc</a> - The transfer function (e.g. gamma)
* <a href='#gamut-colorprimaries'>color_primaries</a> - e.g. bt709, rec2020, display-p3
* <a href="ColorPreservation.html#tvfull">color_range</a> - Is it tv vs. full range
* <a href="ColorPreservation.html">color_space</a> - The Y'CbCr matrix (e.g. bt709), or RGB

For a detailed breakdown of which browsers support which flags, see [Color fidelity for Web Browsers](https://lf-aswf.atlassian.net/wiki/spaces/PRWG/pages/11274627/Color+fidelity+for+Web+Browsers). The FFmpeg docs are sparse on this; some of the better information is in [FFmpeg/pixfmt.h at master](https://github.com/FFmpeg/FFmpeg/blob/master/libavutil/pixfmt.h).

## Transfer function tests (color_trc flag)

This is setting the transfer function, which is typically going to be related to the gamma of the display. The test
files below were made with the `-color_trc` flag on an FFmpeg older than 7.1; from 7.1, set the transfer with
`setparams=color_trc=...` instead. The browser results are from screenshots taken in 2022 (in `browsercompare/`), with
no browser versions recorded. There are a number of existing gamma profiles, e.g. bt709 or sRGB, as well as gamma 2.2 and 2.8. bt709 is rather useless, so we recommend sRGB as the default.

For more details see the [Color-TRC Comparison for OSX](tests/greyramp-osx/compare.html).

### sRGB

Tagged `iec61966-2-1` (the sRGB spec is defined as [iec61966-2-1](https://en.wikipedia.org/wiki/SRGB)). This appears to be the most reliable one: it worked in Chrome, Firefox and Safari on macOS and in Chrome on Windows (2022). It's a shame that the flag has to be so cryptic.

<table class='compare'>
<TR><TD><img width=400 src="tests/greyramp-osx/greyscale-srgb.png"/></TD><TD>Source sRGB PNG</TD></TR>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-srgb.mp4"></video></TD><TD>MP4 video should match the PNG</TD></TR>
</table>

### bt709

Tagged `bt709` (AKA rec709). This produces the most confusing results. Chrome on Windows treats it as sRGB, but on macOS (Safari, and Chrome in our 2022 test) it follows the camera BT.709 curve, which roughly matches gamma 1.95. NOTE: browsers have no support at all for BT.1886, which is what we would conventionally use for the TV gamma of 2.4. The closest you can get is QuickTime on macOS. See [Apple QuickTime gamma](#apple-quicktime-gamma-and-bt1886) for the workaround.

<table  class='compare'>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-rec709.mp4"></video></TD><TD>This is the bt709 mp4.</TD></TR>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-gamma195.mov"></video></TD><TD>This is a QuickTime file with a gamma of 1.95 (it only plays in Safari). This should be nearly identical to the above bt709 mp4, which implies macOS is correctly interpreting camera bt709.</TD></TR>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-srgb.mp4"></video></TD><TD>This is the srgb.mp4 which may match the bt709 result. For Chrome on Windows, this should match bt709, which implies it's treating it as sRGB.</TD></TR>
</table>

Screenshots
<table class='compare'>
<TR><TD><img width=400 src="browsercompare/chrome-rec709-windows-color_trc1.png"/></TD><TD>Screenshot of MP4 in Chrome on Windows</TD></TR>
<TR><TD><img width=400 src="browsercompare/safari-rec709-osx-color_trc1.png"/></TD><TD>Screenshot of MP4 in Safari on macOS</TD></TR>
</table>

### Gamma 2.2

Tagged `gamma22`. This does not work correctly on macOS (Safari and Chrome, 2022); in Chrome on Windows it looked roughly right.

<table class='compare'>
<TR><TD><img width=400 src="tests/greyramp-osx/greyscale-g22.png"/></TD><TD>Source gamma 2.2 PNG</TD></TR>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-gamma22.mp4"></video></TD><TD>MP4 video should match the PNG</TD></TR>
</table>

### Gamma linear

Tagged `linear`. This is unlikely to ever be used for video, but it does make a good test that something is working.

<table class='compare'>
<TR><TD><img width=400 src="tests/greyramp-osx/greyscale-lin.png"/></TD><TD>Source linear PNG</TD></TR>
<TR><TD><video width=400><source src="tests/greyramp-osx/greyscale-lin.mp4"></video></TD><TD>MP4 video should match the PNG</TD></TR>
</table>

### Apple Quicktime Gamma and bt1886

Apple has a workaround for QuickTime files that lets you set the gamma explicitly: a `gama` atom, written with
`-movflags write_colr+write_gama -mov_gamma 2.4`. In Safari on macOS (2022) this gave the gamma 2.4 of BT.1886. You
can use the same flags for any other gamma.

Set the transfer to unknown in the filter chain, with `setparams=...:color_trc=unknown`, so that the `colr` atom gives
no transfer function and the player uses the gamma instead. FFmpeg writes the `gama` atom whatever the transfer is, but
with a known transfer in `colr`, that is presumably what macOS uses (not measured). From FFmpeg 7.1 the
`-color_trc unknown` flag is ignored, and the source's transfer is passed through: from a PNG with an sRGB chunk, that
is sRGB (13). `+write_colr` is needed here because the transfer is unspecified; without it, no `colr` is written.

<!---
name: test_movgama
sources: 
- sourceimages/smptehdbars_10.dpx.yml
- sourceimages/chip-chart-1080-16bit-noicc.png.yml
comparisontest:
   - testtype: ycbcr
     # Limits (10-bit code values): above the zscale result for this command (8-bit output): white -0.04/-0.08, mean 0.008/0.17, p99 0/4 on the 10-bit bars and 16-bit chip chart (FFmpeg 9.1; passes on 6.1.6, 9.0.2 and 9.1, 2026-12-09). The same command with scale fails white_error (3.96/2.2) and mean_error (0.64/0.96).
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
       less: 0.3
     - assert: stringmatch
       value: color_primaries
       string: bt709
     - assert: stringmatch
       value: color_transfer
       string: unknown
     - assert: stringmatch
       value: colr
       string: nclc 1/2/1
-->
```console
ffmpeg -framerate 24 -start_number 1 -i inputfile.%04d.png \
    -pix_fmt yuv420p \
    -vf "zscale=matrix=709:range=limited:filter=lanczos,setparams=color_primaries=bt709:color_trc=unknown" \
    -c:v libx264 -t 5 -crf 18  -color_range tv -colorspace bt709 -color_primaries bt709 \
    -color_trc unknown -movflags write_colr+write_gama -mov_gamma 2.4 outputfile.mov
```

### Summary

We recommend tagging the transfer function as sRGB (`iec61966-2-1`). If you need a gamma of 2.4 (BT.1886), which browsers do not support, the [`-mov_gamma` workaround](#apple-quicktime-gamma-and-bt1886) above gives it on Apple hardware; otherwise tag the transfer function as unknown with `setparams=color_trc=unknown` and make sure your monitor is set correctly.

## Gamut colorprimaries

Normally web browsers use the bt709 color gamut (which is different from the bt709 gamma), but in theory you could define your media as having a wider gamut, e.g. DCI-P3 or rec2020. The files below show a PNG and MP4 file defined using the rec2020 gamut, so depending on which monitor you are using it will show different text. This is similar to the excellent [WIDE>Gamut](https://www.wide-gamut.com/) test page.

<table class='compare' width='100%'>
<TR><TH>PNG file</TH><TH>MP4 file (which should match PNG file)</TH></TR>
<TR><TD><img width='316' src="tests/gamuttests/iccgamut/ps-combined-rec2020-g2.2.png"/></td><td><video   width='316'   ><source src='tests/gamuttests/iccgamut/greyscale-rec2020.mp4' type='video/mp4'/></video></td></TR>
</table>

<table class='compare' width='100%'>
<TR><TD><img width='316' src="browsercompare/gamut-all.png"/></TD><TD>What the image should look like if nothing is working, or you have a rec2020 monitor.</TD></TR>
<TR><TD><img width='316' src="browsercompare/gamut-displayp3-raw.png"/></TD><TD>What the image should look like if you have a display-p3 monitor.</TD></TR>
</table>

In our 2022 tests, Chrome on Windows, and Safari and Chrome on iOS, appeared to assume the display is sRGB. This has
not been re-tested: current iPhones and iPads with P3 screens may well show P3. In theory the Chrome setting
`chrome://flags/#force-color-profile` (paste it into the address bar) should give you some control over this, but it
seemed to be ignored.

## Web Review Testing<a name="webreview"></a>

See:

* [Color Tag Testing Overview](compare.html): an overview of the video color tag tests for web review.
* [Comparing different outputs for -color_trc](tests/greyramp-osx/compare.html) - Shows what `-color_trc` does, compared with embedding in MOV and PNG.
* [Gamut test](tests/gamuttests/gamut-tags/gamut-test.html) - PNGs tagged with ICC profiles and cICP, and MP4s, in BT.2020 and P3
  containers: which tags a viewer reads, and whether it clips or compresses color outside the screen's gamut.
