import os
import platform
import re
import signal
import subprocess
import sys
import webbrowser
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

CLASSPATH_SEPARATOR = os.pathsep


def mojang_os_name() -> str:
    if IS_WINDOWS:
        return "windows"
    return "osx" if IS_MAC else "linux"


def api_os_key() -> str:
    if IS_WINDOWS:
        return "Windows"
    return "macOS" if IS_MAC else "Linux"


def is_musl_system() -> bool:
    if not IS_LINUX:
        return False
    import glob
    return bool(glob.glob("/lib/ld-musl-*") or glob.glob("/usr/lib/ld-musl-*"))


def is_musl_java_path(path) -> bool:
    return IS_LINUX and ("musl" in str(path).lower()) != is_musl_system()


def azul_os_name() -> str:
    if IS_WINDOWS:
        return "windows"
    if IS_MAC:
        return "macos"
    return "linux_musl" if is_musl_system() else "linux_glibc"


def archive_extension() -> str:
    return "zip" if IS_WINDOWS else "tar.gz"


def machine_arch() -> str:
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64", "x64"):
        return "x64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    if machine in ("i386", "i686", "x86"):
        return "x86"
    return machine


_NATIVE_ARCH_SUFFIX = re.compile(
    r"-(?:natives-(?:linux|windows|macos|osx)|linux|osx)-(arm64|arm32|aarch_64|aarch64|x86_64|x86|x64)$"
)
_ARCH_ALIASES = {"aarch_64": "arm64", "aarch64": "arm64", "x86_64": "x64"}


def library_matches_arch(path) -> bool:
    match = _NATIVE_ARCH_SUFFIX.search(Path(path).stem.lower())
    if not match:
        return True
    arch = match.group(1)
    return _ARCH_ALIASES.get(arch, arch) == machine_arch()


def java_executable(java_home, console: bool = False) -> Path:
    java_home = Path(java_home)
    if IS_WINDOWS:
        return java_home / "bin" / ("java.exe" if console else "javaw.exe")
    return java_home / "bin" / "java"


def find_java_home(root) -> Path | None:
    root = Path(root)
    if not root.exists():
        return None
    exe = "java.exe" if IS_WINDOWS else "java"
    candidates = [root] + [p for p in root.iterdir() if p.is_dir()]
    for candidate in candidates:
        for home in (candidate, candidate / "Contents" / "Home"):
            if (home / "bin" / exe).exists():
                return home
    return None


def azul_arch() -> str:
    return {"x64": "x64", "arm64": "aarch64", "x86": "x86"}.get(machine_arch(), machine_arch())


def arch_tokens() -> tuple:
    arch = machine_arch()
    if arch == "x64":
        return ("-x64", "_x64", "-amd64", "_amd64")
    if arch == "arm64":
        return ("aarch64", "arm64")
    return ("i686", "-x86", "_x86")


def detached_process_kwargs() -> dict:
    if IS_WINDOWS:
        return {"creationflags": 0x00000008 | 0x00000200}
    return {"start_new_session": True}


def linux_package_format() -> str:
    try:
        text = open("/etc/os-release", encoding="utf-8").read().lower()
    except OSError:
        return "deb"
    ids = " ".join(l.split("=", 1)[1] for l in text.splitlines() if l.startswith(("id=", "id_like=")))
    if any(x in ids for x in ("fedora", "rhel", "centos", "suse", "rocky", "alma")):
        return "rpm"
    return "deb"


def make_tree_executable(folder) -> None:
    if IS_WINDOWS:
        return
    bin_dir = Path(folder) / "bin"
    if bin_dir.is_dir():
        for item in bin_dir.iterdir():
            if item.is_file():
                try:
                    item.chmod(item.stat().st_mode | 0o111)
                except OSError:
                    pass


def open_path(path) -> None:
    path = str(path)
    try:
        if IS_WINDOWS:
            os.startfile(path)
        elif IS_MAC:
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        webbrowser.open(Path(path).resolve().as_uri())


def terminate_process(proc: subprocess.Popen, force: bool = False) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        if IS_WINDOWS:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"] if force else ["taskkill", "/PID", str(proc.pid), "/T"],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            return
        sig = signal.SIGKILL if force else signal.SIGTERM
        if os.getpgid(proc.pid) != os.getpgid(0):
            os.killpg(os.getpgid(proc.pid), sig)
        else:
            proc.send_signal(sig)
    except (ProcessLookupError, OSError):
        pass


def _windows_registry_version() -> str | None:
    import winreg
    from Config import REGISTRY_KEY_PATH, REGISTRY_VALUE_NAME

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, REGISTRY_KEY_PATH, 0, winreg.KEY_READ | view) as key:
                    value, _ = winreg.QueryValueEx(key, REGISTRY_VALUE_NAME)
                    if value:
                        return str(value)
            except OSError:
                continue
    return None


def _file_version() -> str | None:
    from Config import APP_ROOT

    try:
        text = (APP_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def read_installed_version() -> str | None:
    try:
        return _windows_registry_version() if IS_WINDOWS else _file_version()
    except Exception:
        return None