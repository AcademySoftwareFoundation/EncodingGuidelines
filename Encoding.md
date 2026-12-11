---
layout: default
nav_order: 4
title: Codec Comparisons
description: "Which codec to use for web review, desktop review, editorial, delivery and HDR, with bit depths, browser support and benchmark comparisons."
has_children: true

---

# Codec Comparisons

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

FFmpeg supports over 100 video codecs, but only a fraction are worth a deeper look.

We focus on codecs that meet at least one of these conditions:

* Supported by common web browsers.
* Have good compression ratios with good color fidelity.
* Supported by common apps, e.g. Resolve, RV, Avid.
* Commonly requested as a delivery format by studios or clients.

## Which codec for which job

| Job | Codec | Notes |
| :--- | :--- | :--- |
| Web and browser review | [H.264](Encodeh264.html), or [AV1](EncodeAv1.html) / [VP9](EncodeVP9.html) where supported | 4:2:0. H.264 plays almost everywhere; see the [Encoding Cheatsheet](Quickstart.html#h264-encoding-from-an-image-sequence-for-web-review). |
| Desktop review (RV, OpenRV) | [H.264](Encodeh264.html) 4:4:4 10-bit, or [ProRes](EncodeProres.html) | 4:4:4 avoids chroma subsampling. |
| Editorial (Avid) | [DNxHD/DNxHR](EncodeDNXHD.html) | In MXF or MOV; see also [Adding Timecode and Editorial Workflow](EditorialWorkflow.html). |
| Client delivery, Resolve, Mac | [ProRes](EncodeProres.html) 422 HQ | ProRes 4444 for 4:4:4 or alpha. |
| Intra-frame, open standard | [OpenAPV](EncodeOpenAPV.html), [HTJ2K](EncodeHTJ2K.html) | Newer, with less player support. |
| Avoiding the Y'CbCr conversion | See [RGB Encoding](RGBEncoding.html) | HEVC, VP9, DNxHR 444 and others can store RGB. |
| HDR | See [HDR Encoding](enctests/HDR_Encoding.html) | |

Whichever codec you pick, we recommend converting RGB to Y'CbCr with [`zscale`](EncodeZscale.html); see
[RGB to Y'CbCr Conversion](ColorPreservation.html) for why. If a codec page's command behaves differently on your
FFmpeg version, see [FFmpeg Version Changes](FFmpegChanges.html).

## Codecs reviewed <a name="encode"></a>

| Codec Family | FFmpeg encoder | Bit depth | Pixel format supported | Web Support | HDR |
| ------------ | ------------ | ------------ | ------------ | ------------ | ------------ |
| [H.264](Encodeh264.html) | `libx264` | 8 10 | Y'CbCr 4:4:4, 4:2:2, 4:2:0 | All browsers for 8-bit 4:2:0; Firefox fails 10-bit, 4:2:2 and 4:4:4 on Windows, 4:4:4 on macOS; Chrome on one Linux machine gave no frame for 10-bit | Yes (HLG and PQ) |
| [VP9](EncodeVP9.html) | `libvpx-vp9` | 8 10 12 | Y'CbCr 4:2:0, 4:2:2, 4:4:4; RGB 8, 10, 12-bit | Chrome, Edge, Firefox (12-bit RGB fails); Safari on macOS 4:2:0 only; not on iOS; 10-bit failed in Chrome on one Linux machine | Yes |
| [HEVC/H.265](EncodeHevc.html) | `libx265` | 8 10 12 | Y'CbCr 4:2:0, 4:2:2, 4:4:4; RGB 8, 10, 12-bit | Depends on OS and GPU* | Yes |
| [HEVC/H.265](EncodeHevc.html) | `hevc_videotoolbox` | 8 10 | Y'CbCr 4:2:0; 4:2:2 10-bit from FFmpeg 8.0 | Depends on OS and GPU* | Yes |
| [AV1](EncodeAv1.html) | `libsvtav1` | 8 10 | Y'CbCr 4:2:0 | Chrome Firefox Edge, Safari on devices with an AV1 hardware decoder; 10-bit failed in Chrome on one Linux machine | Yes |
| [ProRes](EncodeProres.html) | `prores_ks` | 10 | Y'CbCr 4:4:4:4, 4:4:4, 4:2:2 | Not tested | Yes (metadata in MOV only) |
| [DNxHD/DNxHR](EncodeDNXHD.html) | `dnxhd` | 8 10 | Y'CbCr 4:2:2; 4:4:4 and RGB at 10-bit only | no | Yes (10-bit; MXF loses the content light level) |
| [MJPEG](EncodeMJPEG.html) | `mjpeg` | 8 | Y'CbCr 4:2:0, 4:2:2, 4:4:4 | no | no |
| [OpenAPV](EncodeOpenAPV.html) | `liboapv` (FFmpeg 8.0+) | 10 12 | Y'CbCr 4:4:4:4, 4:4:4, 4:2:2 | no | yes |
| [VP8](EncodeVP8.html) | `libvpx` | 8 | Y'CbCr 4:2:0 | Chrome Firefox Edge (not tested by us) | no |
| [HTJ2K](EncodeHTJ2K.html) | external encoder (OpenJPH, Kakadu), wrapped with `-c:v copy` | 8 to 16 | RGB (via OpenImageIO); JPEG 2000 can also store Y'CbCr | no | ? |

\* HEVC support in browsers depends on the operating system and GPU. In our tests (November and December 2026; see [Web Browser Codec Results](tests/codec_web_tests/codec_web_results.html)), Safari, Chrome, Edge and Firefox on macOS, and Safari and Chrome on an iPad, played every HEVC movie. On Windows with an NVIDIA RTX 5070 Ti, Chrome played all of them and Edge only 4:2:0 at 8 and 10-bit, with no Microsoft HEVC license needed; both decode on the GPU, and with GPU acceleration disabled Edge played none. On Linux, Chrome played none, and Firefox played all but 12-bit RGB, and only with FFmpeg installed. Firefox on Windows (a different PC, with an NVIDIA GTX 980) played 8-bit 4:2:0 and 10-bit 4:2:0, 4:2:2 and 4:4:4, but not 8-bit 4:2:2 or 4:4:4, or 12-bit. HEVC RGB shows the right colors in few browsers; see [RGB Encoding](RGBEncoding.html).

For a high-level comparison we encoded four 10-bit clips with FFmpeg 9.0.2, converting with `zscale` as we recommend and aiming for a VMAF score above 98 (`chimera_wind`, the hardest clip, gets 97.3 to 98.3 with the inter-frame codecs, 98.6 with MJPEG, and over 99.6 with DNxHR and ProRes). `libx264` and `libsvtav1` were encoded at 8 and 10-bit 4:2:0, `libvpx-vp9` and `libx265` at 10-bit 4:2:0, DNxHR HQX and ProRes 422 HQ at 10-bit 4:2:2, and MJPEG at 8-bit 4:4:4. The settings are in [`codec_tests.yml`](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/enctests/test_wedge_configs/codec_tests.yml); for codec flags, and how we picked the parameters, see each codec's page.

| ![](enctests/reference-results/codec-test-encode_time.png)  Comparing encoding time for codecs applied to different media. |
| ![](enctests/reference-results/codec-test-filesize.png) Comparing file size for codecs applied to different media. |
| ![](enctests/reference-results/codec-test-vmaf_harmonic_mean.png) Comparing VMAF score for codecs applied to different media. |
| ![](enctests/reference-results/codec-test-psnr_y_harmonic_mean.png) Comparing PSNR-Y harmonic mean for codecs applied to different media.|

## Uncompressed Codecs

FFmpeg supports a few uncompressed codecs that are useful for testing. We don't recommend any of them for day-to-day use. For uncompressed Y'CbCr there is also [Y4M](https://wiki.multimedia.cx/index.php/YUV4MPEG2) (YUV4MPEG2), a simple container: a plain header followed by raw frames.

| Codec | Description | Pix Fmt | Notes |
|:----------|:-----------|:-----------|:-----------|
| v410 | 444 10-bit | yuv444p10le | Encoder removed in FFmpeg 9.0 (deprecated in 8.0); `-c:v rawvideo -pix_fmt v30xle` writes the same MOV fourcc |
| v408 | 4444 8-bit with alpha | yuva444p | QuickTime compatible. Encoder removed in FFmpeg 9.0; use `-c:v rawvideo -pix_fmt uyva` |
| v308 | 444 8-bit packed | yuv444p | Encoder removed in FFmpeg 9.0; use `-c:v rawvideo -pix_fmt vyu444` |
| v210 | 422 10-bit | yuv422p10le yuv422p | |
| r210 | RGB 10-bit | gbrp10le | |
| png | PNG inside QuickTime (MOV), 8 or 16-bit, with or without alpha | rgb24 rgba rgb48be rgba64be pal8 gray ya8 gray16be ya16be monob | |

## Other codecs worth considering

These codecs may be worth considering later.

| Codec | Profile description | Pix Fmt | Notes |
|:----------|:-----------|:-----------|:-----------|
| hap | HAP and HAPQ codec | rgba | [HAP](https://hap.video/using-hap.html) - Fast GPU decompression, at the expense of file size |
| LCEVC | | | [Low Complexity Enhancement Video Coding](https://docs.v-nova.com/v-nova/lcevc/reference-applications/ffmpeg) |

### See Also

* <https://blog.frame.io/2017/02/13/compare-50-intermediate-codecs/>
* Another reference for encoding options is the [FFmpeg VFX encoding wiki page](https://trac.ffmpeg.org/wiki/Encode/VFX), although it is a little out of date.
