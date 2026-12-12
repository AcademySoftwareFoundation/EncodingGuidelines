---
layout: default
nav_order: 4.7
title: JPEG 2000 HTJ2K Encoding
description: "High-throughput JPEG 2000 (HTJ2K) encoding with OpenJPH and OpenImageIO, wrapping the frames in a movie with FFmpeg, and quality settings."
parent: Codec Comparisons
---

# HTJ2K - High Throughput JPEG 2000

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

HTJ2K is an extension of the JPEG 2000 standard, which is widely used in digital cinema. It promises significantly faster encoding and decoding for a small loss of compression efficiency.

The key advantages of HTJ2K include:

1. Visually lossless compression with high throughput.
2. About 10 times faster than JPEG 2000 (8 to 17 times in our tests with OpenJPH and Kakadu on a 4K 12-bit frame; higher figures are quoted elsewhere).  
3. Resolution scalability: lower resolutions can be extracted without fully decoding the file.  
4. Frame-based (intra-frame) compression. Each frame is encoded independently, which is ideal for random-access playback and scrubbing, and means encoding parallelizes easily.  
5. 8- to 16-bit precision is widely supported. The standard goes higher (OpenJPH supports up to 32-bit integer), but many tools do not.  
6. Open standard and royalty-free, based on ISO/IEC 15444-15.  
7. GPU support (although not yet open-sourced).  
8. Compression is wavelet based, which for live-action is considered superior to the DCT compression of ProRes.

The Digital Cinema Initiatives (DCI) specification uses the older J2K standard, with:

* 12-bit per color component  
* CIE XYZ color space  
* A maximum of 250 Mbit/s, whether it's 2K (2048x1080) or 4K (4096x2160) at 24 fps.  
* 500 Mbit/s for [high-frame-rate](https://www.dcimovies.com/recommended-practice) (60/96/120 fps; not checked by us)
* 32x32 code-blocks and CPRL progression

Rate control has limited support in the open-source tools.

[HTJ2K](https://lists.aswf.io/g/openexr-dev/attachment/5389/0/openexr+ht-v10.pdf) is available in OpenEXR (from 3.4) as a lossless compression option, which is reported to give smaller files and faster encoding and decoding than PIZ (not tested by us). This is an example of HTJ2K usage with floating point, which is supported by the format, but not widely used.

See -

* [https://github.com/chafey/HTJ2KResources](https://github.com/chafey/HTJ2KResources)  
* [https://htj2k.com/](https://htj2k.com/)  
* [HTJ2K Discord Server](https://discord.gg/U4Zbq7RGDn)

## File Extensions

Typically the intermediate HTJ2K file uses a `.j2c` extension. Wrapping the resulting image sequence into an MXF or MOV file lets you store metadata in the container.

Apart from a comment parameter, `.j2c` files have few options for additional metadata.  

## HTJ2K Encoding

HTJ2K can be encoded with Blackmagic Resolve, which uses Kakadu. Other open-source encoders include:

* [https://github.com/aous72/OpenJPH](https://github.com/aous72/OpenJPH)  
  * Up to 32-bit integer (from 0.18; float input as PFM, lossless only); SIMD code paths from SSE to AVX512.  
* [https://github.com/osamu620/OpenHTJ2K](https://github.com/osamu620/OpenHTJ2K)  
  * Up to 12-bit only; includes QFactor (see below).  
* [https://github.com/GrokImageCompression/grok](https://github.com/GrokImageCompression/grok)  
  * Fork of OpenJPEG; includes some rate control.

The above are all per-frame encoders. For image sequences, see [oiiotool](#openimageio-htj2k) below.

Commercial Decoders

* [https://comprimato.com/products/comprimato-jpeg2000/](https://comprimato.com/products/comprimato-jpeg2000/) (GPU and software)  
* [https://kakadusoftware.com/toolkit/kakadu-ht/](https://kakadusoftware.com/toolkit/kakadu-ht/) (GPU and software)  
* [https://docs.nvidia.com/cuda/nvjpeg2000/index.html](https://docs.nvidia.com/cuda/nvjpeg2000/index.html) (GPU)

### OpenJPH - ojph_compress

`ojph_compress` is part of the OpenJPH library. It reads PGM, PPM, PFM, TIFF and raw files, and DPX (10-bit packed or 16-bit RGB only; 12-bit DPX is rejected, OpenJPH 0.26), and writes `.j2c` files, but only one frame at a time.

An example:

```console
ojph_compress -i INPUTFRAME.0001.tif -o OUTPUTFRAME.0001.j2c -qstep 0.001 
```

### OpenImageIO HTJ2K

[OpenImageIO](https://openimageio.readthedocs.io/en/latest/oiiotool.html) has been updated to support HTJ2K, using the OpenJPH library, from OIIO 3.1.6. OIIO must be built against OpenJPH 0.21.2 or later, which it finds through CMake (e.g. with `CMAKE_PREFIX_PATH`).  
The advantages of using OpenImageIO (OIIO) over `ojph_compress` are:

* Color space conversion rather than requiring an additional step.  
* Built-in batch conversion.  
* More options for image source, including OpenEXR.

Creating HTJ2K files can be done on the command line with `oiiotool`, e.g.:

```console
oiiotool --frames STARTFRAME-ENDFRAME --parallel-frames -i INPUTFRAMESEQ.%05d.tif \
     --compression htj2k --attrib jph:qstep 0.001 -o OUTPUTFRAMESEQ.%05d.j2c
```

Without the `jph:qstep` attribute, lossless mode is used, which is typically quite a bit smaller than many other compression schemes, but typically not small enough for reviews.

| Flag | Description |
| --- | --- |
| `--attrib jph:qstep 0.001` | Interval size used to quantize wavelet coefficients. It roughly maps to the meaningful bit depth of the resulting picture (see the [note below](#encoding-guidelines-benchmarks)). |
| `--attrib jph:block_size 64,64` | The code-block size. 64,64 is the default in OIIO, OpenJPH, OpenJPEG and Kakadu, and usually gives a smaller file; Digital Cinema (DCI) profiles require 32,32. |
| `--attrib jph:prog_order RPCL` | (see [below](#progression-order)). |

While JPEG 2000 can support Y'CbCr, the OpenImageIO implementation only generates RGB.

### HTJ2K Wrapping J2C files in container

There are a number of advantages to having the J2C files in a container:

* Easier to transport a single file, rather than an image sequence.  
* Allows additional metadata to be stored in the container header.  
* In some cases, an index table in the right container could improve seek time, although this may require additional development to support it.

FFmpeg can add `.j2c` files to a container with the following command:

```console
ffmpeg -f image2 -framerate 24 -i JPEGFILES.%05d.j2c -c:v copy outputfile.mov
```

This also works for MP4, MXF and MKV, and the codestream is copied unchanged (FFmpeg 6.1.6 and 9.1). The wrapped
file has no color tags (no `colr` atom in MOV), and `-color_range`, `-colorspace`, `-color_primaries` and
`-color_trc` have no effect when stream copying.

### Encoding Guidelines Benchmarks

The charts below show how different `qstep` values affect encode time, file size and quality. They were made with `oiiotool` from 12-bit DPX sources, and decoded with an FFmpeg 8.0 development build (July 2025).

| ![](enctests/reference-results/htj2k-qstep-test-encode_time.png)  Qstep values against encoding time. |
| ![](enctests/reference-results/htj2k-qstep-test-filesize.png) Qstep values against file size. |
| ![](enctests/reference-results/htj2k-qstep-test-vmaf_harmonic_mean.png) Qstep values against VMAF harmonic mean. |
| ![](enctests/reference-results/htj2k-qstep-test-psnr_y_harmonic_mean.png) Qstep values against PSNR. |

Note: `qstep` maps roughly to 1/(2^bit-depth): 0.0039 for 8-bit, 0.00098 for 10-bit and 0.00024 for 12-bit.

So for 10-bit data, start at about 0.001; values up to 0.003 give smaller files at some loss of quality.

## QFactor

As an alternative to setting the qstep, with the [https://github.com/osamu620/OpenHTJ2K](https://github.com/osamu620/OpenHTJ2K) encoder you can set the quality with a [QFactor](https://ds.jpeg.org/documents/jpeg2000/wg1n100430-098-COM-Guideline_on_controlling_JPEG_2000_image_quality_using_a_single_parameter.pdf) flag. This is closer to the JPEG 0-100 quality setting. It is also a little more refined than setting qstep allowing it to use different qsteps for different sub-bands of the image.

In testing with OpenHTJ2K it feels nicer than the fractional `qstep`, but for our needs we typically want a value of 99 or 100 (`Qfactor` is an integer; 99.5 gives the same file as 99).

The QFactor graphs below were made from 16-bit TIFF sources, although OpenHTJ2K is documented as 12-bit only (16-bit lossless did not decode correctly in our test); treat them as indicative.

| ![](enctests/reference-results/htj2k-qfactor-test-encode_time.png)  QFactor values against encoding time. |
| ![](enctests/reference-results/htj2k-qfactor-test-filesize.png) QFactor values against file size. |
| ![](enctests/reference-results/htj2k-qfactor-test-vmaf_harmonic_mean.png) QFactor values against VMAF harmonic mean. |
| ![](enctests/reference-results/htj2k-qfactor-test-psnr_y_harmonic_mean.png) QFactor values against PSNR Y harmonic mean. |

## Progression Order {#progression-order}

The progression order (typically the `prog_order` flag in OpenJPH, or `jph:prog_order` in OIIO) defines how the compressed image data is organized in the codestream.

| Flag | Meaning | When to use it |
| :---- | :---- | :---- |
| LRCP | Layer -\> Resolution -\> Component -\> Position | Good for progressive quality over the full image, particularly useful if you have multiple layers (not currently supported by OIIO). |
| RLCP | Resolution -\> Layer -\> Component -\> Position | Prioritizes lower resolutions: you can load all layers at a lower resolution, then the higher resolutions. |
| RPCL | Resolution -\> Position -\> Component -\> Layer | Optimized for random access and tiling. |
| PCRL | Position -\> Component -\> Resolution -\> Layer | Less common. Spatial prioritization; good for large images where you view zoomed-in sections. |
| CPRL | Component -\> Position -\> Resolution -\> Layer | Used when components are needed separately, e.g. Y'CbCr where you might just want Y first, rarely used in VFX. |

Of these, RPCL and LRCP are the two most common progression orders. OIIO does not currently support layers, so really LRCP and RLCP are very similar.

For many cases position can be ignored, unless you start generating particularly large images where you are only interested in part of that large picture. For example, a 360-degree video where you view only part of the picture. There you may also want to tweak the codec's precinct parameters.

## HTJ2K Decoding and Playback

HTJ2K decoding is included in the OpenJPEG library from 2.5.0, which OIIO uses. However, it uses an older, slower version of the code that became OpenJPH (about 7 times slower than `ojph_expand` on a 4K frame), so it is not suitable for playback. FFmpeg cannot use OpenJPEG for decoding (its `libopenjpeg` decoder was removed in 6.1), and cannot encode HTJ2K.

FFmpeg has its own HTJ2K decoder from 6.1, but it only decodes OpenJPH files correctly from 7.1: 6.1 and 7.0 log "unsupported marker 0xFF50" and give wrong pixels (58 12-bit code values off on a lossless OpenJPH file in our test). From 7.1 lossless files decode exactly. It is about half the speed of OpenJPH single-threaded.

Playback is somewhat limited, but [OpenRV](https://github.com/AcademySoftwareFoundation/OpenRV) added HTJ2K support in 3.0 (July 2025), decoding with OpenJPH, both as image sequences of J2C files, as well as wrapped in MXF, MOV or MP4 containers.

The tests below are with OpenRV 3.0 configured with 12 threads and a 4 GB buffer.  
The test was to pick a frame rate where OpenRV is able to load a buffer at a rate sufficient to play long image sequences without stuttering or pausing (i.e. it can load the cache at least as fast as the playback).

|  | M2 Max MacBook Pro | Intel i9, Windows |
| :---- | :---- | :---- |
| HTJ2K qstep=0.0009 4K |  35 fps |  |
| HTJ2K qstep=0.001 4K | 35 fps | 43 fps |
| HTJ2K qstep=0.002 8K | 6 fps | 11 fps |
| HTJ2K qstep=0.002 8K loading 4K resolution | 40 fps |  |

Note: the higher performance on Windows is from the additional optimization on Windows hardware. The performance for 4K playback is acceptable for cinema content and does have quite a bit of optimization compared to OpenJPEG and FFmpeg.  
Playback performance can also be improved using [Kakadu](https://kakadusoftware.com/) and [Comprimato](https://comprimato.com/) commercial decoders, although pure GPU-based ones may not perform well within OpenRV.

[Blackmagic Resolve](https://www.blackmagicdesign.com/uk/products/davinciresolve) can also play back HTJ2K J2C image sequence files. However, it does not appear to recognize J2C files in containers.

## Future work

* Adding HTJ2K to other players such as xSTUDIO  
* Adding resolution control to be able to load ½ and ¼ resolution images from the source.  
* Auto-switching resolutions based on playback performance.  
* Floating point support, and HDR support. (Good to get feedback on this).  
* Being able to load HTJ2K files from an S3 bucket, contained in an MXF file.
