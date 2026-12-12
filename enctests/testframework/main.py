import os
import sys
import hashlib
from copy import deepcopy
import time
import yaml
import json
import fileseq
import shlex
import argparse
import subprocess
import platform

from pathlib import Path
from .test_suite import TestSuite, SourceConfig
from .encoders import encoder_factory, destination_from_config

import opentimelineio as otio

# Test config files
from .utils import (
    create_clip,
    get_media_info,
    get_source_path,
    get_nearest_model,
    get_test_metadata_dict,
    get_source_metadata_dict
)

from .utils.outputTemplate import processTemplate, outputSummaryIndex
from .utils.versionChanges import outputVersionChanges
from . import bitdepth_compare
from . import ycbcr_compare
from .stream_metadata import stream_metadata, build_info
from .encoders.ffmpeg_encoder import CAPABILITIES

ENCODE_TEST_SUFFIX = '.yml'
SOURCE_SUFFIX = '.yml'

# We assume macos and linux both have the same binary name
FFMPEG_BIN = os.getenv(
    'FFMPEG_BIN',
    sys.platform in ['win', 'win32'] and 'ffmpeg.exe' or 'ffmpeg'
)

IDIFF_BIN = os.getenv(
    'IDIFF_BIN',
    sys.platform in ['win', 'win32'] and 'idiff.exe' or 'idiff'
)


VMAF_MODEL_DIR = os.getenv(
    'VMAF_MODEL_DIR',
    '/usr/share/vmaf'
)

# We used AVIF to keep the file-size down for web site of results, but for in-house
# use its better to use PNG.
#OUTPUT_STILL_IMAGE_FORMAT = "avif"
#OUTPUT_FFMPEG_COMPRESSION_FLAGS = " -crf 23 -still-picture 1 -cpu-used 4 "
OUTPUT_STILL_IMAGE_FORMAT = "png"
OUTPUT_FFMPEG_COMPRESSION_FLAGS = " "

if not Path(VMAF_MODEL_DIR, "vmaf_v0.6.1.json").exists():
    print(f"WARNING: Cannot find VMAF configuration files at path {VMAF_MODEL_DIR}, this is defined by the environment variable VMAF_MODEL_DIR.")
    exit(1)

def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--sources',
        action='store',
        nargs='+',
        default=[""],
        help='Provide a list of paths to sources in stead of running all '
             'from source folder. '
             'Please note this overrides the --source-folder argument.'
    )

    parser.add_argument(
        '--source-folder',
        action='store',
        default='./sources',
        help='Where to look for source media files'
    )

    parser.add_argument(
        '--test-config-dir',
        action='store',
        default='./test_configs',
        help='Where to look for *.yml files containing test descriptions'
    )

    parser.add_argument(
        '--test-config',
        action='store',
        dest='test_config_file',
        default=None,
        help='Specify a single test config file to run'
    )

    parser.add_argument(
        '--prep-sources',
        action='store_true',
        default=False,
        help='Create *.yml files from media in --source-folder used as sources '
             'in encoding tests'
    )


    parser.add_argument(
        '--verbose',
        action='store_true',
        default=False,
        help='Be verbose in the progress.'
    )

    parser.add_argument(
        '--force',
        action='store_true',
        default=False,
        help='Force generation of results.'
    )

    parser.add_argument(
        '--encoded-folder',
        action='store',
        default='', # If its '', we determine the path procedurally.
        help='Where to store the encoded files'
    )


    parser.add_argument(
        '--results-folder',
        action='store',
        default='./results',
        help='Basepath for all the results, not used if --encoded-folder is defined.'
    )

    parser.add_argument(
        '--encode-all',
        action='store_true',
        default=False,
        help=argparse.SUPPRESS
        # help='Encode all tests. Default to only encoding new tests'
    )

    parser.add_argument(
        '--skip-reports',
        action='store_true',
        default=False,
        help='Skip any report generation (default: False).'
    )

    parser.add_argument(
        '--output',
        action='store',
        default='',
        help='Path to results file including ".otio" extension '
             '(default: ./encoding-test-results.otio)'
    )

    args = parser.parse_args()

    if args.output != '' and not args.output.endswith('.otio'):
        args.output += '.otio'

    return args


def create_config_from_source(path, startframe=None):
    config_data = {'images': False}

    media_info = get_media_info(path, startframe)
    if not media_info:
        return

    config_data.update(media_info)

    if startframe:
        config_data['images'] = True

    config_path = path.with_suffix(path.suffix + SOURCE_SUFFIX)
    with open(config_path, 'wt') as f:
        yaml.dump(config_data, f, SafeDumper, indent=4, sort_keys=False)
        print(f'Successfully wrote source file: "{config_path}"')


def scantree(args, path, suffix=None):
    """Recursively yield DirEntry objects for given directory."""
    for entry in os.scandir(path):
        if entry.is_dir(follow_symlinks=False):
            sequences = fileseq.findSequencesOnDisk(entry.path)
            if args.prep_sources and sequences:
                for sequence in sequences:
                    if sequence.extension().endswith(SOURCE_SUFFIX):
                        # Can ignore any .source files.
                        continue
                    if sequence.length() < 2:
                        yield from scantree(args, entry.path, suffix)
                    else:
                        yield sequence
            else:
                yield from scantree(args, entry.path, suffix)

        else:
            if suffix and not entry.path.endswith(suffix):
                continue

            yield entry


def create_source_config_files(args):
    """ Create source config files based on ffprobe results. """

    # for item in os.scandir(root):
    for item in scantree(args, args.source_folder):
        startframe = None
        if isinstance(item, fileseq.FileSequence):
            startframe = item.start()
            pad = f'%0{item.zfill()}d'
            item.setFramePadding(pad)
            path = Path(item.format("{basename}{padding}{extension}"))
            print("Got path:", path)
            #path = Path(item.format('%D%h') + pad + item.format('%t'))

        else:
            #path = Path(str(item.path))
            path = Path(str(item))

        if path.suffix == SOURCE_SUFFIX:
            # We only register new media
            continue

        create_config_from_source(path, startframe=startframe)

    print(
        'Done creating source files. '
        'Make sure to do adjustments of in point, duration and so on.'
    )

def get_source_configs(args, root_path, config_type):
    sourceconfigs = []
    for item in scantree(args, root_path, suffix=config_type):
        path = Path(item.path)
        if path.suffix == config_type:
            try:
                sourceconfigs.append(SourceConfig(path))
            except Exception as e:
                print(f"ERROR: Failed to load source config {path} error is: {e}")

    return sourceconfigs


def get_test_configs(args, root_path, config_type):
    configs = []
    for item in scantree(args, root_path, suffix=config_type):
        path = Path(item)
        if path.suffix == config_type:
            try:
                configs.append(TestSuite(path))
            except Exception as e:
                print(f"ERROR: Failed to load test config {path} error is: {e} skipping it.")

    return configs


def vmaf_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using vmaf.
    source_clip -- The original clip that the new media is based on.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    This creates a results dictionary with the following parameters:
    vmaf - the vmaf comparison metric.
    psnr - the PSNR dictionary.
    psnr_y - The PSNR lumanance value.
    psnr_cb, psnr_cr - the PNSR chrominance.
    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """
    vmaf_cmd = '\
{ffmpeg_bin} \
{reference} \
-i "{distorted}" \
-frames:v {duration} \
-lavfi \
\"[0:v]setpts=PTS-STARTPTS[reference]; \
[1:v]setpts=PTS-STARTPTS[distorted]; \
[distorted][reference]\
libvmaf=log_fmt=json:\
log_path=compare_log.json:\
feature="name=psnr":feature="name=cambi":feature="name=vif":\
model=path={vmaf_model}:n_threads=4\" \
-f null -\
'

    if not distorted.exists():
        results = {'success': False,
            'testresult': "No movie generated."
        }
    
        enc_meta = get_test_metadata_dict(test_ref)
        enc_meta['results'].update(results)
        return

    # Get settings from metadata used as basis for encoded media
    source_meta = get_source_metadata_dict(source_clip)
    input_args = ''
    if source_meta.get('images'):
        input_args = f"-start_number {source_meta.get('in')}"

    reference = f'{input_args} -i "{source_path}" '

    # Assuming all encoded files are video files for now

    cmd = vmaf_cmd.format(
        ffmpeg_bin=FFMPEG_BIN,
        reference=reference.replace("\\", "/"),
        distorted=distorted.as_posix(),
        duration=source_meta.get('duration'),
        vmaf_model=get_nearest_model(int(source_meta.get('width', 1920)))
    )
    print(f'VMAF command: {cmd}', file=log_file_object)
    log_file_object.flush() # Need to flush it to make sure its before the subprocess logging.

    env = os.environ
    compare_log = Path("compare_log.json")
    if compare_log.exists():
        # Make sure we remove the old one, so that we know one is generated.
        compare_log.unlink()
    process = subprocess.Popen(
            shlex.split(cmd),
            stdout=log_file_object,
            stderr=log_file_object,
            universal_newlines=True,
            env=env
        )
    process.wait()
    if not compare_log.exists():
        results = {'result': 'Failed to run'}
        enc_meta = get_test_metadata_dict(test_ref)
        enc_meta['results'].update(results)
        print(f"\tFailed to generate {compare_log.name}")
        print(f"Failed to generate {compare_log.name}", file=log_file_object)
        return
    
    with compare_log.open(mode='rb') as f:
        raw_results = json.load(f)

    results = {
        'vmaf': raw_results['pooled_metrics'].get('vmaf'),
        'psnr': raw_results['pooled_metrics'].get('psnr'),   # FFmpeg < 5.1
        'testresult': "Completed"
    }

    # TODO Do this as a pretty print.
    print(f"--- VMAF output\n {raw_results['pooled_metrics']}", file=log_file_object)

    # FFmpeg >= 5.1 have split psnr results
    if not results['psnr']:
        for key in ['psnr_y', 'psnr_cb', 'psnr_cr']:
            results[key] = raw_results['pooled_metrics'].get(key)

    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(results)

def _escape_libvmaf_path(path, backslashes):
    """Escape the drive colon of a Windows path for use inside a libvmaf filter option.

    The command line goes through shlex.split (halves backslash pairs) before ffmpeg sees it.
    log_path then needs 2 backslashes (filtergraph + option list unescape) and the model path
    7 (libvmaf also parses it), so 3 and 13 are written here. No-op on other platforms."""
    if sys.platform not in ('win32', 'win') or len(path) < 2 or path[1] != ':':
        return path
    return path[0] + '\\' * backslashes + path[1:]


def vmaf3_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using vmaf. This is slightly different to the vmaf_compare
    since we convert the source clip into a y4m format. 
    source_clip -- The original clip that the new media is based on.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    This creates a results dictionary with the following parameters:
    vmaf - the vmaf comparison metric.
    psnr - the PSNR dictionary.
    psnr_y - The PSNR lumanance value.
    psnr_cb, psnr_cr - the PNSR chrominance.
    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """

    vmaf_cmd = '\
{ffmpeg_bin} \
{reference} \
-i "{distorted}" \
-lavfi \
\"libvmaf=log_fmt=json:\
log_path={compare_log}:\
feature="name=psnr|name=cambi|name=vif|name=float_ms_ssim":\
model=path={vmaf_model}:n_threads=6\" \
-f null -\
'

    if not distorted.exists():
        results = {'success': False,
            'testresult': "No movie generated."
        }

        enc_meta = get_test_metadata_dict(test_ref)
        enc_meta['results'].update(results)
        return
    
    source_meta = get_source_metadata_dict(source_clip)
    input_args = ''
    if source_meta.get('images'):
        input_args = f"-start_number {source_meta.get('in')}"

    reference = f'{input_args} -i "{source_path}" '

    env = os.environ

    compare_log = Path(f"{distorted.as_posix()}-compare_log.json")

    cmd = vmaf_cmd.format(
        ffmpeg_bin=FFMPEG_BIN,
        reference=reference.replace("\\", "/"),
        compare_log=_escape_libvmaf_path(compare_log.as_posix(), 3),
        distorted=distorted.as_posix(),
        duration=source_meta.get('duration'),
        vmaf_model=_escape_libvmaf_path(get_nearest_model(int(source_meta.get('width', 1920))), 13)
    )
    print(f'VMAF command: {cmd}', file=log_file_object)
    log_file_object.flush() # Need to flush it to make sure its before the subprocess logging.

    if compare_log.exists():
        # Make sure we remove the old one, so that we know one is generated.
        compare_log.unlink()
    process = subprocess.Popen(
            shlex.split(cmd),
            stdout=log_file_object,
            stderr=log_file_object,
            universal_newlines=True,
            env=env
        )
    process.wait()
    if not compare_log.exists():
        results = {'result': 'Failed to run'}
        enc_meta = get_test_metadata_dict(test_ref)
        enc_meta['results'].update(results)
        print(f"\tFailed to generate {compare_log.name}")
        print(f"Failed to generate {compare_log.name}", file=log_file_object)
        return
    
    with compare_log.open(mode='rb') as f:
        raw_results = json.load(f)

    results = {
        'vmaf': raw_results['pooled_metrics'].get('vmaf'),
        'cambi': raw_results['pooled_metrics'].get('cambi'),
        'float_ms_ssim': raw_results['pooled_metrics'].get('float_ms_ssim'),
        'psnr': raw_results['pooled_metrics'].get('psnr'),   # FFmpeg < 5.1
        'testresult': "Completed"
    }

    # TODO Do this as a pretty print.
    print(f"--- VMAF output\n {raw_results['pooled_metrics']}", file=log_file_object)

    # FFmpeg >= 5.1 have split psnr results
    if not results['psnr']:
        for key in ['psnr_y', 'psnr_cb', 'psnr_cr']:
            results[key] = raw_results['pooled_metrics'].get(key)

    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(results)

def identity_compare(source_dict, source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using ffmpeg identity.
    We allow it to compare one wedge to another.

    compare_movie -- The image we are comparing to, which by default we assume is the output of the first test.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    This creates a results dictionary with the following parameters:
    mean_error 
    rms_error
    peak_snr
    max_error
    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """
    if source_clip not in source_dict:
        source_dict[source_clip] = distorted
        enc_meta = get_test_metadata_dict(test_ref)
        result = {'success': True, 'testresult': "Reference Image", 'stopProcessing': True}

        enc_meta['results'].update(result)
        return
    compare_movie = source_dict[source_clip]

    filter = "identity"
    filterquery = "identity"
    default_app_template = "{ffmpeg_bin} -nostats -hide_banner -i \"{originalfile}\" -i \"{newfile}\" -lavfi {filter} -f null -"
    apptemplate = comparisontestinfo.get("testtemplate", default_app_template)

    if "compare_image" in comparisontestinfo:
        compare_movie = comparisontestinfo.get("compare_image")

    if not distorted.exists():
        result = {'success': False,
            'testresult': "No movie generated."
        }
    else:
        cmd = apptemplate.format(originalfile=compare_movie, 
                                 newfile=distorted.as_posix(), 
                                 filter=filter,
                                 ffmpeg_bin=FFMPEG_BIN)
        print(f"\n\{filter} command: {cmd}", file=log_file_object)
        
        cmdresult = subprocess.run(shlex.split(cmd), 
                                check=False, 
                                capture_output=True, text=True
                                )
        lines = cmdresult.stderr.splitlines()
        print("\n".join(lines), file=log_file_object)
        if len(lines) < 2 or cmdresult.returncode != 0:
            result = {'testresult': f"Unable to run ffmpeg, error code {cmdresult.returncode}",
                      'returncode': cmdresult.returncode,
                      'success': False
            }
        else:
            result = {'success': True, 'testresult': lines[-1]}
            for line in lines[-5:]:
                if filterquery+" " not in line:
                    continue
                line = line.split(f" {filterquery} ")[1]
                kv_pairs = line.split(" ")
    
                # Create a dictionary from the list
                for pair in kv_pairs:
                    key, value = pair.split(":")
                    result[key] = float(value)

    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(result)
    print(f"--- {filter} output\n {result}", file=log_file_object)




def build_y4m(source_clip: dict, source_path: str, comparisontestinfo: dict, log_file_object) -> str:
    """
    Make sure the y4m equivalent of the source_clip exists.
    """
        # Get settings from metadata used as basis for encoded media
    source_meta = get_source_metadata_dict(source_clip)
    input_args = ''
    framerange=''
    if source_meta.get('images'):
        input_args = f"-start_number {source_meta.get('in')}"
        endframe = int(source_meta.get('in'))+int(source_meta.get('duration')) - 1
        framerange = f".[{source_meta.get('in')}-{endframe}]"

    reference = f'{input_args} -i "{source_path}" '

    env = os.environ

    y4m_pix_fmt = comparisontestinfo.get('pix_fmt', 'yuv444p16')
    # Stored as lossless FFV1 by default; raw .y4m of a 200 frame sequence is several GB.
    y4m_ext = comparisontestinfo.get('ext', '.mkv')
    y4m_codec = '-c:v ffv1 ' if y4m_ext == '.mkv' else ''
    y4m_source = f"{source_path}-{y4m_pix_fmt}{framerange}{y4m_ext}"
    y4m_convert_cmd = '{ffmpeg_bin} {reference} {ffmpegflags} -sws_flags spline+accurate_rnd+full_chroma_int -vf "scale=in_range=full:in_color_matrix=bt709:out_range=tv:out_color_matrix=bt709" -y {y4m_source}'
    y4mcmd = y4m_convert_cmd.format(
        ffmpeg_bin=FFMPEG_BIN,
        reference=reference.replace("\\", "/"),
        ffmpegflags=f"-strict -1 -pix_fmt {y4m_pix_fmt} {y4m_codec}",
        y4m_source=y4m_source.replace("\\", "/"))
    
    if not os.path.exists(y4m_source) or os.path.getsize(y4m_source) == 0:
        print(f'Creating y4m file command: {y4mcmd}', file=log_file_object)
        log_file_object.flush() # Need to flush it to make sure its before the subprocess logging.
        process = subprocess.Popen(
                shlex.split(y4mcmd),
                stdout=log_file_object,
                stderr=log_file_object,
                universal_newlines=True,
                env=env
            )
        process.wait()

    return y4m_source

def psnr_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using ffmpeg identity.
    We allow it to compare one wedge to another.

    compare_movie -- The image we are comparing to, which by default we assume is the output of the first test.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    This creates a results dictionary with the following parameters:
    mean_error 
    rms_error
    peak_snr
    max_error
    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """


    y4m_source = build_y4m(source_clip, source_path, comparisontestinfo, log_file_object)
    compare_movie = y4m_source

    filter = "psnr"
    filterquery = "PSNR"
    default_app_template = "{ffmpeg_bin} -nostats -hide_banner -i \"{originalfile}\" -i \"{newfile}\" -lavfi {filter} -f null -"
    apptemplate = comparisontestinfo.get("testtemplate", default_app_template)

    if "compare_image" in comparisontestinfo:
        compare_movie = comparisontestinfo.get("compare_image")

    if not distorted.exists():
        result = {'success': False,
            'testresult': "No movie generated."
        }
    else:
        cmd = apptemplate.format(originalfile=compare_movie, 
                                 newfile=distorted.as_posix(), 
                                 filter=filter,
                                 ffmpeg_bin=FFMPEG_BIN)
        print(f"\n\{filter} command: {cmd}", file=log_file_object)

        cmdresult = subprocess.run(shlex.split(cmd), 
                                check=False, 
                                capture_output=True, text=True
                                )
        lines = cmdresult.stderr.splitlines()
        print("\n".join(lines), file=log_file_object)
        if len(lines) < 2 or cmdresult.returncode != 0:
            result = {'testresult': f"Unable to run ffmpeg, error code {cmdresult.returncode}",
                      'returncode': cmdresult.returncode,
                      'success': False
            }
        else:
            result = {'success': True, 'testresult': lines[-1]}
            for line in lines[-4:]:
                if filterquery+" " not in line:
                    continue
                line = line.split(f" {filterquery} ")[1]
                kv_pairs = line.split(" ")

                # Create a dictionary from the list
                for pair in kv_pairs:
                    key, value = pair.split(":")
                    result[key] = float(value)

    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update({'ffmpeg_psnr': result})
    print(f"--- {filter} output\n {result}", file=log_file_object)

def frame_extract(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using ffmpeg identity.
    We allow it to compare one wedge to another.

    source_clip -- The original clip that the new media is based on.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    success - Boolean, was the test a success. 
    """
    
    default_app_template = "{idiff_bin} {originalfile} {newfile} -abs -scale 20 -o {newfilediff}"
    apptemplate = comparisontestinfo.get("testtemplate", default_app_template)

    default_extract_template = "ffmpeg -y -i {newfile}  -sws_flags lanczos+accurate_rnd+full_chroma_inp+full_chroma_int -pred mixed -pix_fmt rgb48be -vf scale=in_color_matrix=bt709:out_color_matrix=bt709  -frames:v 1 {OUTPUT_FFMPEG_COMPRESSION_FLAGS} {newpngfile}"
    extract_template = comparisontestinfo.get("extracttemplate", default_extract_template)

    distorted_name = distorted.name

    distortedpng = Path(distorted.parent, distorted.stem+f"-encoded.{OUTPUT_STILL_IMAGE_FORMAT}")
    if not distorted.exists():
            result = {'success': False,
              'testresult': "No movie generated."
            }
            cmdresult = 1
    else:
        extractcmd = extract_template.format(ffmpeg_bin=FFMPEG_BIN, 
                                             newfile=distorted.as_posix(), 
                                             OUTPUT_FFMPEG_COMPRESSION_FLAGS=OUTPUT_FFMPEG_COMPRESSION_FLAGS,
                                             newpngfile=distortedpng.as_posix()
                                             )
        print(f"\n------------\nAbout to extract with cmd:{extractcmd}", file=log_file_object)
        log_file_object.flush()
        result = {'success': False,
                'testresult': "undefined"
        }
        process = subprocess.Popen(
                    shlex.split(extractcmd),
                    stdout=log_file_object,
                    stderr=log_file_object,
                    universal_newlines=True
                )

        process.wait()

        cmdresult = process.returncode


    # Lets copy over the original file to the results folder, and convert it to PNG so it can be used in the report.
    source_meta = get_source_metadata_dict(source_clip)
    input_args = ''
    if source_meta.get('images'):
        input_args = f"-start_number {source_meta.get('in')}"

    reference = f'{input_args} -i "{source_path}" '

    default_convert_template = "ffmpeg -y {reference} -sws_flags lanczos+accurate_rnd+full_chroma_inp+full_chroma_int -pred mixed -pix_fmt rgb48be -vf scale=in_color_matrix=bt709:out_color_matrix=bt709  -frames:v 1 {OUTPUT_FFMPEG_COMPRESSION_FLAGS} {newpngfile}"
    extract_template = comparisontestinfo.get("default_convert_template", default_convert_template)

    sourcefolder = distorted.parent.parent.parent.parent / "source_images"
    if not sourcefolder.exists():
        sourcefolder.mkdir(parents=True, exist_ok=True)
    source_path_name = source_path.name
    if ".%0" in source_path_name:
        source_path_name = source_path_name.split(".%0")[0]
    sourcepng = Path(sourcefolder, source_path_name).with_suffix(f".{OUTPUT_STILL_IMAGE_FORMAT}")
    if not sourcepng.exists():
        convertcmd = default_convert_template.format(ffmpeg_bin=FFMPEG_BIN, 
                                             reference=reference.replace("\\", "/"),
                                             OUTPUT_FFMPEG_COMPRESSION_FLAGS=OUTPUT_FFMPEG_COMPRESSION_FLAGS,
                                             newpngfile=sourcepng.as_posix()
                                             )
        print(f"\n------------\nAbout to convert with cmd:{convertcmd}", file=log_file_object)
        log_file_object.flush()
        process = subprocess.Popen(
                    shlex.split(convertcmd),
                    stdout=log_file_object,
                    stderr=log_file_object,
                    universal_newlines=True
                )

        process.wait()

        cmdresult = process.returncode
    
    if cmdresult != 0:
        result['testresult'] = "Unable to extract file for test"
    else:
        result = {'success': True, 'testresult': "ok"}
    
    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update({'sourcepng': sourcepng.as_posix(),
                                'relsourcepng': "../../../../source_images/"+ sourcepng.name,
                                'distortedpng': distortedpng.as_posix(),})
    return result

    
def idiff_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using OIIO idiff.
    This requires that we extract the movie into an image to do the comparison. We really only want to do this for single frames. This is a good test for checking the color is good.

    source_clip -- The original clip that the new media is based on.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    This creates a results dictionary with the following parameters:
    mean_error 
    rms_error
    peak_snr
    max_error
    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """
    default_app_template = "{idiff_bin} {originalfile} {newfile} -abs -scale 20 -o {newfilediff}"
    apptemplate = comparisontestinfo.get("testtemplate", default_app_template)

    default_extract_template = "ffmpeg -y -i {newfile} -compression_level 10 -sws_flags lanczos+accurate_rnd+full_chroma_inp+full_chroma_int -pred mixed -pix_fmt rgb48be -vf scale=in_color_matrix=bt709:out_color_matrix=bt709  -frames:v 1 {OUTPUT_FFMPEG_COMPRESSION_FLAGS} {newpngfile}"
    extract_template = comparisontestinfo.get("extracttemplate", default_extract_template)

    # Allow a different image to be compared with, useful for 422 or 420 encoding.
    sourcepng = comparisontestinfo.get("compare_image", source_path.as_posix())

    distortedpng = Path(distorted.parent, distorted.stem).with_suffix(f".{OUTPUT_STILL_IMAGE_FORMAT}")
    diffpng = Path(distorted.parent, distorted.stem + "-x20diff").with_suffix(f".{OUTPUT_STILL_IMAGE_FORMAT}")

    if not distorted.exists():
            result = {'success': False,
              'testresult': "No movie generated."
            }
            cmdresult = 1
    else:
        extractcmd = extract_template.format(ffmpeg_bin=FFMPEG_BIN, 
                                             newfile=distorted.as_posix(), 
                                             OUTPUT_FFMPEG_COMPRESSION_FLAGS=OUTPUT_FFMPEG_COMPRESSION_FLAGS,
                                             newpngfile=distortedpng.as_posix()
                                             )
        print(f"\n------------\nAbout to extract with cmd:{extractcmd}", file=log_file_object)
        log_file_object.flush()
        result = {'success': False,
                'testresult': "undefined"
        }
        process = subprocess.Popen(
                    shlex.split(extractcmd),
                    stdout=log_file_object,
                    stderr=log_file_object,
                    universal_newlines=True
                )

        process.wait()

        cmdresult = process.returncode
        
    if cmdresult != 0:
        result['testresult'] = "Unable to extract file for test"
    else:
        cmd = apptemplate.format(originalfile=sourcepng, 
                                 newfile=distortedpng.as_posix(),
                                OUTPUT_FFMPEG_COMPRESSION_FLAGS=OUTPUT_FFMPEG_COMPRESSION_FLAGS,
                                idiff_bin=IDIFF_BIN, 
                                newfilediff=diffpng.as_posix())
        print(f"\n\nIdiff command: {cmd}", file=log_file_object)
        
        try:
            output = subprocess.run(shlex.split(cmd), check=False, stdout=subprocess.PIPE).stdout
        except FileNotFoundError as e:
            print(f"ERROR: File not found, when executing {cmd}, check that the executable exists, (Exception {e})")
            # We are in pretty bad shape if we cannot extract a frame.
            # If it cannot find it for this test, its likely to fail for other
            # tests, so we are going to exit.
            exit(1)
        lines = output.decode("utf-8").splitlines()
        print("\n".join(lines), file=log_file_object)
        if len(lines) < 2:
            result['testresult'] = "Unable to run idiff"
            result['success'] = False
        else:
            result = {'success': True, 'testresult': lines[-1]}
            for line in lines[:-1]:
                if " = " not in line:
                    continue
                key, value = line.split(" = ")
                key = key.strip().replace(" ", "_").lower()
                if key == "max_error":
                    value, location = value.split(" @ ")
                    result['max_location'] = location
                else:
                    value = value.strip()
                result[key] = float(value)
    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(result)


def yuvdiff_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the sourceclip to the test_ref using ffmpeg
    We typically will generate a single frame using the first frame.

    source_clip -- The original clip that the new media is based on.
    test_ref    -- The generated movie we are testing.
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    result - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """

    y4m_source = build_y4m(source_clip, source_path, comparisontestinfo, log_file_object)
    compare_movie = Path(y4m_source)

        
    source_meta = get_source_metadata_dict(source_clip)
    input_args = ''
    if source_meta.get('images'):
        input_args = f"-start_number {source_meta.get('in')}"

    reference = f'{input_args} -i "{source_path}" '


    default_app_template = "ffmpeg {reference} -i \"{newfile}\" -q:v 2 -filter_complex \"[0:v]select='eq(n\,0)',format=yuv444p12[ref];[1:v]select='eq(n\,0)',format=yuv444p12[test];[ref][test]blend=all_mode=subtract[diff];[diff]extractplanes=y+u+v[y][u][v];[y]format=gray12le,lut='val*20+2048'[y6];[u]format=gray12le,lut='val*20+2048'[u6];[v]format=gray12le,lut='val*20+2048'[v6];[y6][u6][v6]mergeplanes=0x001020:format=yuv444p12[out]\"  -map \"[out]\" -frames:v 1 -y {OUTPUT_FFMPEG_COMPRESSION_FLAGS} {newfilediff}"
    apptemplate = comparisontestinfo.get("testtemplate", default_app_template)

    diffpng = Path(distorted.parent, distorted.stem + f"-x20diff.{OUTPUT_STILL_IMAGE_FORMAT}")

    if not compare_movie.exists():
            result = {'success': False,
              'testresult': "No movie generated."
            }
            cmdresult = 1
    else:
        cmd = apptemplate.format(reference=reference, 
                                 newfile=distorted.as_posix(),
                                    OUTPUT_FFMPEG_COMPRESSION_FLAGS=OUTPUT_FFMPEG_COMPRESSION_FLAGS,
                                newfilediff=diffpng.as_posix())
        print(f"\n\nyuvdiff command: {cmd}", file=log_file_object)
        
        try:
            output = subprocess.run(shlex.split(cmd), 
                                    check=False, 
                                    stderr=subprocess.STDOUT,
                                    stdout=subprocess.PIPE).stdout
        except FileNotFoundError as e:
            print(f"ERROR: File not found, when executing {cmd}, check that the executable exists, (Exception {e})")
            # We are in pretty bad shape if we cannot extract a frame.
            # If it cannot find it for this test, its likely to fail for other
            # tests, so we are going to exit.
            exit(1)
        lines = output.decode("utf-8").splitlines()
        print("\n".join(lines), file=log_file_object)
        if len(lines) < 2:
            result = {'success': False, 'testresult': "Unable to run ffmpeg"}
        else:
            result = {'success': True, 'testresult': lines[-1]}
            for line in lines[:-1]:
                if " = " not in line:
                    continue
                try:
                    key, value = line.split(" = ")
                    key = key.strip().replace(" ", "_").lower()
                except ValueError as e:
                    print(f"ERROR: Failed to parse line {line} with error {e}")
                    continue
                if key == "max_error":
                    value, location = value.split(" @ ")
                    result['max_location'] = location
                else:
                    value = value.strip()
                result[key] = float(value)
    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(result)

def ycbcr_test(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Compare the first frame of the encode with the ideal conversion of the source, reading the decoded
    planes without any FFmpeg colour conversion. See ycbcr_compare.py.

    comparisontestinfo options:
    matrix -- the Y'CbCr matrix the encode should use: bt709 (default), bt2020nc, bt470bg or smpte170m,
              or auto to use the stream's own tag (checks that the pixels match their tags).
    range  -- the range it should use: tv (default) or pc, or auto to use the stream's tag.
    margin -- pixels either side of an edge left out of max_error (default 8).
    chroma_siting -- false to skip measuring where 4:2:2/4:2:0 chroma sits (about a second per encode).
    The source is the reference, unless its .yml has "reference: <RGB image>" (for JPEG or video sources).
    A 4:2:2/4:2:0 video source can also give "chroma_siting: <name>", where its chroma really is (left, center,
    topleft...), so an RGB result records the siting the decoder assumed.

    Results (errors are in code values at the decoded bit depth, Y'/Cb/Cr or G/B/R planes):
    max_error, max_error_y/cb/cr (or _g/_b/_r) -- the worst error away from edges.
    mean_error, mean_error_y/cb/cr               -- the mean error away from edges.
    max_error_all                                -- the worst error anywhere, including edges.
    p99_error, p99_error_y/cb/cr                 -- the 99th percentile error away from edges; use for lossy codecs.
    white_y, white_y_ideal, white_error          -- mean Y' of the brightest areas, what it should be, and the difference.
    pixels_match                                 -- the matrix and range the pixels match, e.g. "bt709 tv", whatever
                                                    the tags say ("?" where the source cannot tell, "none").
    chroma_siting_measured, chroma_offset_h/_v   -- where the subsampled chroma sits, measured from the pixels:
                                                    a name as ffprobe's chroma_location (left, center, topleft...)
                                                    and the offsets in luma samples (0 co-sited, 0.5 centred).
    chroma_siting_assumed, chroma_shift_h/_v     -- RGB from a source with chroma_siting: the siting the decoder
                                                    assumed, and how far that moved the chroma (0 is right).
    compared_fraction                            -- the fraction of the frame away from edges (0: compared everywhere).
    max_error_10bit, mean_error_10bit, white_error_10bit -- the same in 10-bit code values, for comparing bit depths.
    color_range, color_space, color_primaries, color_transfer, chroma_location -- from ffprobe.
    colr                                         -- the MOV/MP4 colr atom, e.g. "nclx 1/13/1 tv", or "none".
    """
    if not distorted.exists():
        result = {'success': False, 'testresult': "No movie generated."}
    else:
        source_meta = get_source_metadata_dict(source_clip)
        source_file = source_path.as_posix()
        if source_meta.get('reference'):
            # A source that is not RGB (JPEG, video) names the RGB image it should decode to.
            source_file = Path(source_path.parent, source_meta['reference']).as_posix()
        elif source_meta.get('images'):
            source_file = source_file % int(source_meta.get('in'))
        try:
            result = ycbcr_compare.compare(
                source_file, distorted,
                ffmpeg=FFMPEG_BIN,
                ffprobe=FFMPEG_BIN.replace("ffmpeg", "ffprobe"),
                matrix=comparisontestinfo.get("matrix", "bt709"),
                range_=comparisontestinfo.get("range", "tv"),
                margin=comparisontestinfo.get("margin", 8),
                image_path=Path(distorted.parent, distorted.stem + f".{OUTPUT_STILL_IMAGE_FORMAT}"),
                diff_path=Path(distorted.parent, distorted.stem + f"-x20diff.{OUTPUT_STILL_IMAGE_FORMAT}"),
                error_map_path=Path(distorted.parent, distorted.stem + f"-errormap.{OUTPUT_STILL_IMAGE_FORMAT}"),
                error_map_limit=comparisontestinfo.get("error_map_limit", 4.0),
                source_image_path=Path(distorted.parent, f"{source_clip.name}-source.{OUTPUT_STILL_IMAGE_FORMAT}"),
                measure_siting=comparisontestinfo.get("chroma_siting", True),
                source_movie=source_path.as_posix() if source_meta.get('chroma_siting') else None,
                source_siting=source_meta.get('chroma_siting'),
                log=log_file_object)
        except Exception as e:
            # Report it against this test rather than stopping the whole run.
            result = {'success': False, 'testresult': f"Unable to compare: {e!r}"}
    print(f"ycbcr result: {result}", file=log_file_object)
    enc_meta = get_test_metadata_dict(test_ref)
    enc_meta['results'].update(result)


def bitdepth_test(test_ref, distorted, log_file_object):
    """How many bits of precision the encode kept. Needs the bitdepth-steps source; see bitdepth_compare.py.

    Results: effective_bits, distinct_levels (of 64 patches one 12-bit code apart), pix_fmt, bits, and
    pix_fmt_as_requested: whether the file's pix_fmt is the wedge's -pix_fmt. FFmpeg silently picks another one
    if the encoder lacks it. A wedge whose format decodes differently (ProRes 4444) gives expected_pix_fmt.
    """
    if not distorted.exists():
        result = {'success': False, 'testresult': "No movie generated."}
    else:
        try:
            result = bitdepth_compare.compare(distorted, FFMPEG_BIN, FFMPEG_BIN.replace("ffmpeg", "ffprobe"))
        except Exception as e:
            result = {'success': False, 'testresult': f"Unable to compare: {e!r}"}
    enc_meta = get_test_metadata_dict(test_ref)
    wedge = enc_meta['encode_arguments']
    expected = wedge.get('expected_pix_fmt') or wedge.get('-pix_fmt')
    if expected and 'pix_fmt' in result:
        result['pix_fmt_as_requested'] = result['pix_fmt'] == expected
    print(f"bitdepth result: {result}", file=log_file_object)
    enc_meta['results'].update(result)


def framework_commit():
    """The git commit of the test framework, with -dirty if it has uncommitted changes, or unknown."""
    try:
        return subprocess.run(["git", "describe", "--always", "--dirty"], cwd=Path(__file__).parent,
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


_BUILD_INFO = None


def ffmpeg_build_info():
    """The ffmpeg version line, configure options and linked libraries (stream_metadata.build_info), once per run,
    so a change in a library can be told from a change in FFmpeg."""
    global _BUILD_INFO
    if _BUILD_INFO is None:
        _BUILD_INFO = build_info(FFMPEG_BIN)
    return _BUILD_INFO


def apply_known_issue(enc_meta, test_config, source_name):
    """
    Mark a result covered by a `known_issue:` block (wedge or test level, see capabilities.py). On an affected
    version a failure becomes a known issue, and a pass an unexpected pass, so an upstream fix shows up.
    The block can be a list; the first that applies to this build, machine and source is used.
    """
    blocks = enc_meta['encode_arguments'].get('known_issue') or test_config.get('known_issue')
    if hasattr(blocks, 'keys'):
        # One block; in the OTIO metadata it is an AnyDictionary, not a dict.
        blocks = [blocks]
    known = next((b for b in blocks or [] if CAPABILITIES.known_issue_applies(b, source_name)), None)
    if not known:
        return
    result = enc_meta['results']
    note = known.get('note', 'known issue')
    if result.get('success', True):
        result['unexpected_pass'] = True
        result['testresult'] = f"Unexpected pass, check whether this is fixed: {note}"
    else:
        result['known_issue'] = note
        result['testresult'] = f"Known issue: {note} ({result.get('testresult', 'failed')})"


def assertresults_compare(source_clip, test_ref, testname, comparisontestinfo, source_path, distorted, log_file_object):
    """
    Check the results of the tests against known values (or value ranges).
    We assume that we have already run some tests, and just want to check that the values are good.
    
    source_clip -- The original clip that the new media is based on. (not used)
    test_ref    -- The generated movie we are testing.(not used)
    testname    -- The testname we are running.
    comparisontestinfo -- other parameters that can be used to configure the test.

    testresult - Was the test able to run (Completed = Yes)
    success - Boolean, was the test a success. 
    """
    tests = comparisontestinfo.get("tests", [])
    enc_meta = get_test_metadata_dict(test_ref)
    result = enc_meta['results']
    resultstatus = True
    if not result['success']:
        # If the processing wasnt a success, we fail.
        return
    for test in tests:
        if "assert" not in test:
            print(f"WARNING: no test to run in test:{test} expecting a field called assert with the test type.")
            continue
        testname = test.get("assert")
        testvalue = test.get("value") # which field to test.
        if testvalue not in result:
            print(f"Skipping test {test} since value {testvalue} is not in results: {result}")
            continue

        if testname == "between":
            if "between" not in test:
                print(f"WARNING: Skipping test since there is no between values, in: {test}")
            values = test.get("between")
            resultstatus = result[testvalue] > values[0] and result[testvalue] < values[1]
            print(f"{'Pass' if resultstatus else 'Fail'} Parameter:{testvalue} > {values[0]} and {testvalue} < {values[1]} ", file=log_file_object)
        elif testname == "greater":
            if "greater" not in test:
                print(f"WARNING: Skipping test since there is no greater values, in : {test}")
                continue
            value = test.get("greater")
            resultstatus = result[testvalue] > value
            print(f"{'Pass' if resultstatus else 'Fail'} Parameter:{testvalue} > {value}", file=log_file_object)
        elif testname == "less":
            if "less" not in test:
                print(f"WARNING: Skipping test since there is no less values, in :{test}")
                continue
            value = test.get("less")
            resultstatus = result[testvalue] < value

            print(f"{'Pass' if resultstatus else 'Fail'} Parameter:{testvalue} < {value}", file=log_file_object)
        elif testname == "equal":
            if "equal" not in test:
                print(f"WARNING: Skipping test since there is no equal values, in :{test}")
                continue
            value = test.get("equal")
            resultstatus = result[testvalue] == value

            print(f"{'Pass' if resultstatus else 'Fail'} Parameter:{testvalue} == {value}", file=log_file_object)
        elif testname == "stringmatch":
            if "string" not in test:
                print(f"WARNING: Skipping test since there is no string to match in : {test}")
                continue
            value = test.get("string")
            resultstatus = result[testvalue] == value
            print(f"{'Pass' if resultstatus else 'Fail'} Parameter:{testvalue} == {value}", file=log_file_object)
        else:
            print(f"ERROR: Unknown test {testname}")

        if not resultstatus:
            break
    if resultstatus:
        result['success'] = True
        result['testresult'] = "Test Passed"
    else:
        result['success'] = False
        result['testresult'] = "Test Failed"

def prep_sources(args, test_sources=None):
    bin = otio.schema.SerializableCollection()

    # Priority of sources
    # args.source | test_configs | source_folder

    source_configs = []
    #if args.sources:
    #    for path in args.sources:
    #        source_configs.extend(parse_config_file(Path(path)))

    if test_sources:
        source_configs.extend(test_sources)
    else:
        source_configs = get_source_configs(args, args.source_folder, SOURCE_SUFFIX)

    for clipconfig in source_configs:
        test_name = None
        # A tuple indicates the source is from a test_config
        if isinstance(clipconfig, tuple):
            # We need to split source and test name
            clipconfig, test_name = clipconfig

        # Create an OTIO clip
        source_clip = create_clip(clipconfig)

        # Add breadcrumb indicating this source came from a test config.
        if test_name:
            source_clip.metadata['source_test_name'] = test_name

        # Add to bin
        bin.append(source_clip)

    return bin



def run_tests(args, config_data, timeline):
    track_map = {}

    print(f"\n\nRunning test suite {config_data.config_file()}\n")

    # Gather test configs
    tests = config_data.tests()

    for test_config in tests:
        # Check for sources in test configs
        test_sources = test_config.sources()

        identity_distort_clips = {}

        # Prepare sources for tests
        source_bin = prep_sources(args, test_sources)
        for source_clip in source_bin:
            references = source_clip.media_references()
            # Check if source is defined in test config
            source_test_name = source_clip.metadata.get('source_test_name')
            if source_test_name and source_test_name != test_config.get('name'):
                # We don't want to process sources not mentioned in the test
                continue

            # Create an encoder instance
            encoder = encoder_factory(
                source_clip,
                test_config,
                Path(config_data.get("destination"))
            )

            # Run tests and get a dict of resulting media references
            results = encoder.run_wedges(args.verbose)

            comparisontests = test_config.get("comparisontest", [{'testtype': 'vmaf'}])

            # Compare results against source
            source_path, _ = get_source_path(source_clip)
            for test_name, test_ref in results.items():
                # Lets add some machine stats.
                enc_meta = get_test_metadata_dict(test_ref)
                enc_meta['host_config'] = {
                    'os': platform.system(),
                    'os_version': platform.release(),
                    'arch': platform.architecture(),
                    'processor': platform.processor(),
                    'hostname': platform.node(),
                }
                distorted = Path(test_ref.target_url)
                if enc_meta['results'].get('skipped'):
                    # The build or machine lacks something the wedge needs; nothing was encoded.
                    continue

                print(f"Testing: {distorted.name}")
                # What FFmpeg wrote, whatever the comparison, so a change shows up in the change report.
                enc_meta['results'].update(stream_metadata(
                    FFMPEG_BIN, FFMPEG_BIN.replace("ffmpeg", "ffprobe"), distorted,
                    Path(distorted.parent, distorted.stem + ".log")))
                # Send all the log output of the tests to a separate log file.
                log_file = Path(distorted.parent, distorted.stem + "_tests.log")
                with open(log_file, "w") as log_file_object:
                    for test in comparisontests:
                        t1 = time.perf_counter()

                        testtype = test.get("testtype", "vmaf")
                        print(f"\t {testtype}")
                        print("\n######################", file=log_file_object)
                        print(f"Test: {testtype}", file=log_file_object)

                        if testtype == 'identity':
                            identity_compare(identity_distort_clips, source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "vmaf":
                            vmaf_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "ffmpeg_psnr":
                            psnr_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "vmaf3":
                            vmaf3_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "ycbcr":
                            ycbcr_test(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "bitdepth":
                            bitdepth_test(test_ref, distorted, log_file_object)
                        elif testtype == "idiff":
                            idiff_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "yuvdiff":
                            yuvdiff_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "frame_extract":
                            frame_extract(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        elif testtype == "assertresults":
                            assertresults_compare(source_clip, test_ref, test_name, test, source_path, distorted, log_file_object)
                        else:
                            print(f"ERROR: Unknown test type {testtype}, skipping.")
                        enctime = time.perf_counter() - t1
                        print(f"\t\t took: {enctime:.2f} seconds. ")
                        if enc_meta['results'].get('stopProcessing', False):
                            print("Aborting further processing due to 'stopProcessing'", file=log_file_object)
                            break

                apply_known_issue(enc_meta, test_config, source_clip.name)

            # Update dict of references
            references.update(results)

            # Add media references to clip
            source_clip.set_media_references(
                references, source_clip.DEFAULT_MEDIA_KEY
            )

            # Get or create a track to hold test results
            encoder_version = encoder.get_application_version()
            track = track_map.setdefault(
                encoder_version,
                otio.schema.Track(name=encoder_version)
            )

            # We need to copy the clip since there can only be one instance
            # pr/timeline
            # Add clip to track
            if source_clip not in track:
                track.append(deepcopy(source_clip))

    timeline.tracks.extend(track_map.values())


def main():
    args = parse_args()

    # Make sure we have a folder for test configs
    Path(args.test_config_dir).mkdir(parents=True, exist_ok=True)

    if args.prep_sources:
        create_source_config_files(args)
        return

    # Load test config file(s)
    test_configs = []
    if args.test_config_file:
        test_file = Path(args.test_config_file)
        if test_file.is_dir():
            for file in test_file.glob('*.yml'):
                test_configs.append(TestSuite(file))
        else:
            test_configs.append(TestSuite(test_file))

    else:
        test_configs.extend(
            get_test_configs(args, args.test_config_dir, ENCODE_TEST_SUFFIX)
        )

    for test_config in test_configs:
        # Figure out where we are writing the otio file to
        # Which if args.output is not defined it will goto the encode
        # folder based on the first test in the config file.
        destination_folder = destination_from_config(
            test_config,
            args.output,
            Path(args.results_folder)
        )
        output_file = args.output
        if output_file == '':
            # We base it on the test filename
            output_file = destination_folder / f"{Path(test_config.config_file()).stem}.otio"
            print("Outputfile:", output_file)
        
        if not args.force and output_file.exists() and output_file.stat().st_mtime > test_config.config_file().stat().st_mtime:
            #print(f"Skipping test {test_config.config_file()}")
            continue

        # Want to get the encoder version, we make a dummy encoder-factory.

        # Store results in a timeline, so we can view the results in otioview
        timeline = otio.schema.Timeline(name='aswf-encoding-tests')
        timeline.metadata['config_file'] = test_config.config_file().as_posix()
        # So results are only compared across FFmpeg versions when they came from the same config and code
        # (utils/versionChanges.py).
        timeline.metadata['config_sha256'] = hashlib.sha256(test_config.config_file().read_bytes()).hexdigest()
        timeline.metadata['framework_commit'] = framework_commit()
        timeline.metadata.update(ffmpeg_build_info())
        timeline.metadata['test_start'] = time.strftime("%Y-%m-%d %I:%M:%S")
        t = time.time()
        # Run tests
        run_tests(args, test_config, timeline)

        timeline.metadata["test_duration"] = time.time() - t
        timeline.metadata['test_end'] = time.strftime("%Y-%m-%d %I:%M:%S")

        # Serialize to *.otio
        otio.adapters.write_to_file(timeline, str(output_file))

        # Generate any reports (if specified in file)
        if not args.skip_reports:
            processTemplate(test_config, timeline)
    
    # Output the index of all the reports in the specified folder.
    outputSummaryIndex(args.results_folder)
    outputVersionChanges(args.results_folder)


if __name__== '__main__':
    main()
