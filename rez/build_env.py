#!/usr/bin/env python
"""Build the rez packages behind encodingguidelines_env on Linux, Windows or macOS.

Run it with the Python 3.11 that the packages should use:

    python3.11 rez/build_env.py              # Linux, macOS
    py -3.11 rez\\build_env.py                # Windows

It needs rez on the PATH and network access to PyPI. It
  1. binds the platform, arch and os packages, if missing,
  2. makes a python package that points at this interpreter, if missing,
  3. installs requirements.txt with rez-pip (constraints.txt pins the rest),
  4. builds and installs encodingguidelines_env,
  5. resolves the environment and imports everything in it.

FFmpeg is not included. Existing packages are reused, so it is safe to re-run.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

REZ_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(REZ_DIR)
REQUIREMENTS = os.path.join(REPO_DIR, "requirements.txt")
CONSTRAINTS = os.path.join(REZ_DIR, "constraints.txt")
ENV_PACKAGE_DIR = os.path.join(REZ_DIR, "encodingguidelines_env")
PYTHON_SERIES = (3, 11)
IMPORTS = ("numpy, yaml, fileseq, jinja2, pandas, plotly, kaleido, "
           "opentimelineio, OpenImageIO")


def run(command, dry_run, env=None, cwd=None):
    print("+ " + subprocess.list2cmdline(command), flush=True)
    if not dry_run:
        subprocess.check_call(command, env=env, cwd=cwd)


def rez_config(rez, name):
    out = subprocess.check_output([rez, "config", "--json", name], text=True)
    return json.loads(out)


def has_package(rez, request, env):
    return subprocess.call(
        [rez, "search", request], env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


def make_python_package(prefix, dry_run):
    """Write a python package that uses the running interpreter.

    Unlike `rez bind python` it has no os variant, so it keeps resolving after
    OS point releases, and it does not copy the standard library.
    """
    version = "%d.%d.%d" % sys.version_info[:3]
    # Not realpath: that would pin a patch release that an upgrade removes.
    exe = os.path.abspath(getattr(sys, "_base_executable", sys.executable))
    platform_name = {"win32": "windows", "darwin": "osx"}.get(sys.platform, "linux")
    implicit = rez_config(shutil.which("rez"), "implicit_packages")
    arch = next(p for p in implicit if p.startswith("~arch=="))
    arch = "arch-" + arch.split("==", 1)[1]
    variant = ["platform-" + platform_name, arch]

    version_dir = os.path.join(prefix, "python", version)
    root = os.path.join(version_dir, *variant)
    bin_dir = os.path.join(root, "bin")

    if platform_name == "windows":
        # Symlinks need extra rights on Windows. python.exe has a directory to
        # itself there, so put that on the PATH instead.
        path_line = "env.PATH.prepend(%r)" % os.path.dirname(exe)
    else:
        # Link only the interpreter: its directory may be /usr/bin.
        path_line = "env.PATH.prepend('{root}/bin')"

    package = "\n".join([
        "name = 'python'",
        "version = %r" % version,
        "description = %r" % ("Wrapper for " + exe),
        "tools = ['python']",
        "variants = [%r]" % variant,
        "",
        "def commands():",
        "    " + path_line,
        "",
    ])

    print("+ write python-%s package (%s) in %s" % (version, exe, version_dir))
    if dry_run:
        print(package)
        return

    os.makedirs(bin_dir, exist_ok=True)
    if platform_name != "windows":
        for name in ("python", "python3", "python%d.%d" % PYTHON_SERIES):
            link = os.path.join(bin_dir, name)
            if not os.path.lexists(link):
                os.symlink(exe, link)
    with open(os.path.join(version_dir, "package.py"), "w") as f:
        f.write(package)


def requirements():
    with open(REQUIREMENTS) as f:
        lines = [line.strip() for line in f]
    return [line for line in lines if line and not line.startswith("#")]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prefix", help="package repository to install into "
                        "(default: rez's local_packages_path)")
    parser.add_argument("--dry-run", action="store_true",
                        help="show what would be done, without doing it")
    args = parser.parse_args()

    if sys.version_info[:2] != PYTHON_SERIES:
        sys.exit("Run this with Python %d.%d (this is %d.%d)."
                 % (PYTHON_SERIES + sys.version_info[:2]))
    if sys.prefix != sys.base_prefix:
        sys.exit("Run this outside any virtualenv, with the system Python.")
    if subprocess.call([sys.executable, "-E", "-s", "-c", "import pip"]) != 0:
        sys.exit("This Python has no pip (on Linux, install python3.11-pip or "
                 "run `python3.11 -m ensurepip`).")
    rez = shutil.which("rez")
    if not rez:
        sys.exit("rez is not on the PATH.")

    prefix = os.path.abspath(os.path.expanduser(
        args.prefix or rez_config(rez, "local_packages_path")))
    search_path = rez_config(rez, "packages_path")
    if prefix not in search_path:
        search_path = [prefix] + search_path
    env = dict(os.environ, REZ_PACKAGES_PATH=os.pathsep.join(search_path))
    if not args.dry_run:
        os.makedirs(prefix, exist_ok=True)

    for name in ("platform", "arch", "os"):
        if not has_package(rez, name, env):
            run([rez, "bind", "--install-path", prefix, name], args.dry_run, env)

    python_request = "python-%d.%d" % PYTHON_SERIES
    if has_package(rez, python_request, env):
        print("Using the existing %s rez package." % python_request)
    else:
        make_python_package(prefix, args.dry_run)

    for requirement in requirements():
        # -e passes the remaining arguments to pip, so it has to come last.
        run([rez, "pip", "--python-version", "%d.%d" % PYTHON_SERIES,
             "--install", "--prefix", prefix, requirement,
             "-e", "--constraint=" + CONSTRAINTS], args.dry_run, env)

    run([rez, "build", "--install", "--prefix", prefix],
        args.dry_run, env, cwd=ENV_PACKAGE_DIR)

    run([rez, "env", "encodingguidelines_env", "--",
         "python", "-c", "import %s; print('Environment OK')" % IMPORTS],
        args.dry_run, env)

    if prefix not in rez_config(rez, "packages_path"):
        print("\n%s is not in rez's packages_path; add it to REZ_PACKAGES_PATH "
              "or your rezconfig." % prefix)


if __name__ == "__main__":
    main()
