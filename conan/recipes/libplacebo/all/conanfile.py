from conan import ConanFile
from conan.tools.build import stdcpp_library
from conan.tools.env import VirtualBuildEnv
from conan.tools.files import apply_conandata_patches, copy, export_conandata_patches, get, rm, rmdir
from conan.tools.gnu import PkgConfigDeps
from conan.tools.layout import basic_layout
from conan.tools.meson import Meson, MesonToolchain
import os

required_conan_version = ">=2.1"


# Written for EncodingGuidelines (libplacebo is not on conan-center-index). Builds the Vulkan backend with
# shaderc as the SPIR-V compiler and lcms2 for colour management, which is what FFmpeg's libplacebo filter
# uses. No Vulkan loader is linked: FFmpeg passes in its own vkGetInstanceProcAddr when it has a Vulkan device,
# and otherwise a patch makes libplacebo load the loader at run time, so programs still start without Vulkan.
class LibplaceboConan(ConanFile):
    name = "libplacebo"
    description = "Reusable library for GPU-accelerated image/video processing primitives and shaders"
    license = "LGPL-2.1-or-later"
    homepage = "https://code.videolan.org/videolan/libplacebo"
    topics = ("video", "gpu", "vulkan", "shaders", "rendering")
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "with_lcms": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "with_lcms": True,
    }

    def export_sources(self):
        export_conandata_patches(self)

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        basic_layout(self, src_folder="src")

    def requirements(self):
        # libplacebo/vulkan.h includes vulkan/vulkan.h, so the headers are part of its interface.
        self.requires("vulkan-headers/1.4.357.0", transitive_headers=True)
        self.requires("shaderc/2026.4")
        if self.options.with_lcms:
            self.requires("lcms/[>=2.9 <3]")
        self.requires("fast_float/8.4.0", visible=False)

    def build_requirements(self):
        self.tool_requires("meson/[>=1.3 <2]")
        if not self.conf.get("tools.gnu:pkg_config", check_type=str):
            self.tool_requires("pkgconf/[>=2.1 <3]")

    def source(self):
        data = self.conan_data["sources"][self.version]
        get(self, **data["libplacebo"], strip_root=True)
        get(self, **data["jinja"], strip_root=True, destination=os.path.join("3rdparty", "jinja"))
        get(self, **data["markupsafe"], strip_root=True, destination=os.path.join("3rdparty", "markupsafe"))
        apply_conandata_patches(self)

    def generate(self):
        VirtualBuildEnv(self).generate()
        tc = MesonToolchain(self)
        tc.project_options.update({
            "vulkan": "enabled",
            "vk-proc-addr": "disabled",
            "shaderc": "enabled",
            "glslang": "disabled",
            "lcms": "enabled" if self.options.with_lcms else "disabled",
            "opengl": "disabled",
            "d3d11": "disabled",
            "dovi": "enabled",
            "libdovi": "disabled",
            "xxhash": "disabled",
            "unwind": "disabled",
            "demos": False,
            "tests": False,
            "bench": False,
            "fuzz": False,
        })
        tc.generate()
        deps = PkgConfigDeps(self)
        # libplacebo asks pkg-config for "shaderc"; the static Conan package calls itself "shaderc_static".
        deps.set_property("shaderc", "pkg_config_name", "shaderc")
        deps.generate()

    def _copy_vendored_headers(self):
        # libplacebo looks for these in 3rdparty/ (normally git submodules). Using the Conan packages keeps vk.xml
        # in step with the headers that FFmpeg compiles against.
        thirdparty = os.path.join(self.source_folder, "3rdparty")
        vk = self.dependencies["vulkan-headers"].package_folder
        copy(self, "*", src=os.path.join(vk, "include"), dst=os.path.join(thirdparty, "Vulkan-Headers", "include"))
        copy(self, "*", src=os.path.join(vk, "res", "vulkan", "registry"),
             dst=os.path.join(thirdparty, "Vulkan-Headers", "registry"))
        ff = self.dependencies["fast_float"].package_folder
        copy(self, "*", src=os.path.join(ff, "include"), dst=os.path.join(thirdparty, "fast_float", "include"))

    def build(self):
        self._copy_vendored_headers()
        meson = Meson(self)
        meson.configure()
        meson.build()

    def package(self):
        copy(self, "LICENSE", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        meson = Meson(self)
        meson.install()
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))
        rm(self, "*.pdb", self.package_folder, recursive=True)

    def package_info(self):
        self.cpp_info.set_property("pkg_config_name", "libplacebo")
        self.cpp_info.libs = ["placebo"]
        # fast_float is header-only and used only inside libplacebo, so it is not passed on.
        self.cpp_info.requires = ["vulkan-headers::vulkanheaders", "shaderc::shaderc"]
        if self.options.with_lcms:
            self.cpp_info.requires.append("lcms::lcms")
        if not self.options.shared:
            self.cpp_info.defines.append("PL_STATIC")
            if stdcpp_library(self):
                self.cpp_info.system_libs.append(stdcpp_library(self))
        if self.settings.os in ["Linux", "FreeBSD"]:
            self.cpp_info.system_libs.extend(["m", "pthread", "dl"])
        elif self.settings.os == "Windows":
            self.cpp_info.system_libs.append("shlwapi")
