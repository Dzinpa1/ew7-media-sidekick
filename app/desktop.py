"""Windowless Windows desktop controller & system tray host for EasyWorship 7 Media Sidekick.

Runs under portable ``runtime\\pythonw.exe`` (or dev ``.venv\\Scripts\\pythonw.exe``) with zero
visible Command Prompt, native Win32 system tray icon (``ctypes`` — zero extra dependencies),
single-instance mutex protection, readiness-gated browser launch, optional Windows auto-startup,
rotating crash/runtime logs, and graceful Uvicorn shutdown.
"""

from __future__ import annotations

import argparse
import ctypes
import http.client
import logging
import os
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent

logger = logging.getLogger(__name__)

APP_TITLE = "EasyWorship 7 Media Sidekick"
TRAY_WINDOW_CLASS = "EW7MediaSidekickTrayClass"
TRAY_WINDOW_TITLE = "EW7MediaSidekickTrayWindow"
MUTEX_NAME = r"Local\EW7MediaSidekick_SingleInstance"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_REG_VALUE = "EW7MediaSidekick"
DEFAULT_PORT = 8000
MAX_LOG_BYTES = 2 * 1024 * 1024  # 2 MiB rotating log

# Win32 constants
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
WM_COMMAND = 0x0111
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 20
WM_STOP_IF_IDLE = WM_USER + 21
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_CONTEXTMENU = 0x007B

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
IDI_APPLICATION = 32512

MF_STRING = 0x00000000
MF_GRAYED = 0x00000001
MF_CHECKED = 0x00000008
MF_SEPARATOR = 0x00000800
TPM_LEFTALIGN = 0x0000
TPM_BOTTOMALIGN = 0x0020
TPM_RIGHTBUTTON = 0x0002

MB_OK = 0x00000000
MB_ICONERROR = 0x00000010
MB_ICONWARNING = 0x00000030
MB_ICONINFORMATION = 0x00000040

ERROR_ALREADY_EXISTS = 183

# Tray menu command IDs
CMD_OPEN = 1001
CMD_STATUS = 1002
CMD_LAN_INFO = 1003
CMD_AUTOSTART = 1004
CMD_SHORTCUT = 1005
CMD_OPEN_DATA = 1006
CMD_VIEW_LOG = 1007
CMD_EXIT = 1008


def resolve_pythonw_executable(base_dir: Path | None = None) -> Path:
    """Resolve the preferred windowless Python executable (portable runtime -> dev .venv -> sys)."""
    root = (base_dir or PROJECT_ROOT).resolve()
    candidates = (
        root / "runtime" / "pythonw.exe",
        root / ".venv" / "Scripts" / "pythonw.exe",
        Path(sys.executable).with_name("pythonw.exe"),
        Path(sys.executable),
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    return Path(sys.executable)


def configure_desktop_logging(data_dir: Path, *, force_file_streams: bool = False) -> Path:
    """Redirect None/windowless stdout & stderr to a rotating UTF-8 log under /data/sidekick.log."""
    from app.config import require_local_storage

    require_local_storage(data_dir, data_dir / "sidekick.log", data_dir / "sidekick.log.1")
    data_dir.mkdir(parents=True, exist_ok=True)
    log_path = data_dir / "sidekick.log"
    backup_path = data_dir / "sidekick.log.1"

    try:
        if log_path.is_file() and log_path.stat().st_size >= MAX_LOG_BYTES:
            if backup_path.exists():
                backup_path.unlink(missing_ok=True)
            os.replace(log_path, backup_path)
    except OSError:
        pass

    if force_file_streams or sys.stdout is None or sys.stderr is None:
        stream = log_path.open("a", encoding="utf-8", buffering=1)
        if force_file_streams or sys.stdout is None:
            sys.stdout = stream  # type: ignore[assignment]
        if force_file_streams or sys.stderr is None:
            sys.stderr = stream  # type: ignore[assignment]

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8")],
        force=True,
    )
    return log_path


def write_pid_file(data_dir: Path, pid: int | None = None) -> Path:
    """Persist the active Sidekick PID to /data/sidekick.pid."""
    data_dir.mkdir(parents=True, exist_ok=True)
    pid_path = data_dir / "sidekick.pid"
    from app.config import require_local_storage

    require_local_storage(data_dir, pid_path)
    pid_path.write_text(f"{pid or os.getpid()}\n", encoding="utf-8")
    return pid_path


def remove_pid_file(data_dir: Path, expected_pid: int | None = None) -> None:
    """Remove /data/sidekick.pid if it belongs to this process (or unconditionally if expected_pid is None)."""
    pid_path = data_dir / "sidekick.pid"
    from app.config import require_local_storage

    try:
        require_local_storage(data_dir, pid_path)
        if expected_pid is not None:
            content = pid_path.read_text(encoding="utf-8").strip()
            if content and content != str(expected_pid):
                return
        pid_path.unlink(missing_ok=True)
    except (OSError, UnicodeError):
        pass


def show_message_box(title: str, message: str, flags: int = MB_OK | MB_ICONINFORMATION) -> int:
    """Display a native Windows message dialog (safe no-op returning 0 on non-Windows)."""
    if os.name != "nt":
        logger.info("%s: %s", title, message)
        return 0
    user32 = ctypes.windll.user32
    user32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
    user32.MessageBoxW.restype = ctypes.c_int
    return int(user32.MessageBoxW(None, message, title, flags))


def is_server_healthy(port: int = DEFAULT_PORT, timeout: float = 2.0) -> bool:
    """Check the Sidekick readiness marker without consuming arbitrary response bodies."""
    conn: http.client.HTTPConnection | None = None
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        conn.request("GET", "/api/ready", headers={"Host": f"127.0.0.1:{port}"})
        with conn.getresponse() as resp:
            return resp.status == 204 and resp.getheader("X-Sidekick-Ready") == "ew7-v1"
    except (OSError, http.client.HTTPException, TimeoutError):
        return False
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass


def wait_for_server_ready(
    port: int = DEFAULT_PORT,
    *,
    timeout: float = 15.0,
    poll_interval: float = 0.15,
    abort_check: Any = None,
) -> bool:
    """Poll the local server until Sidekick is ready or timeout/abort is reached."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if abort_check is not None and abort_check():
            return False
        if is_server_healthy(port=port, timeout=1.5):
            return True
        time.sleep(poll_interval)
    return False


def open_sidekick_browser(port: int = DEFAULT_PORT) -> None:
    """Open the local Sidekick interface in the user's default browser."""
    url = f"http://127.0.0.1:{port}"
    try:
        if os.name == "nt":
            os.startfile(url)  # type: ignore[attr-defined]
        else:
            webbrowser.open(url)
    except OSError:
        webbrowser.open(url)


def open_local_path(path: Path) -> None:
    """Open a local folder or file in Windows Explorer / default viewer."""
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
    except OSError as exc:
        logger.warning("Could not open %s: %s", path, exc)


# --------------------------------------------------------------------------
# Windows Auto-Startup (HKCU Run Registry Key — Zero Admin Rights Required)
# --------------------------------------------------------------------------


def build_autostart_command(base_dir: Path | None = None) -> str:
    """Build the HKCU Run registry command line launching Sidekick silently into the tray."""
    root = (base_dir or PROJECT_ROOT).resolve()
    pythonw = resolve_pythonw_executable(root)
    return f'"{pythonw}" -m app.desktop --no-browser --base-dir "{root}"'


def is_autostart_enabled(
    *,
    reg_path: str = RUN_REG_PATH,
    value_name: str = RUN_REG_VALUE,
) -> bool:
    """Return True if EW7MediaSidekick is registered under HKCU Run."""
    if os.name != "nt":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, value_name)
            return bool(str(val).strip())
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart_enabled(
    enabled: bool,
    *,
    base_dir: Path | None = None,
    reg_path: str = RUN_REG_PATH,
    value_name: str = RUN_REG_VALUE,
) -> bool:
    """Enable or disable automatic Windows sign-in startup in HKCU Run."""
    if os.name != "nt":
        return False
    import winreg

    if enabled:
        cmd = build_autostart_command(base_dir)
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, cmd)
        return True

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, value_name)
    except FileNotFoundError:
        pass
    return False


# --------------------------------------------------------------------------
# Windows Desktop Shortcut Generator (.lnk with dedicated Sidekick .ico)
# --------------------------------------------------------------------------


def _desktop_folder() -> Path:
    """Use the current user's shell location, including OneDrive and redirected folders."""
    # FOLDERID_Desktop in Windows GUID memory order. No CREATE or DEFAULT_PATH flags.
    folder_id = uuid.UUID("B4BFCC3A-DB2C-424C-B029-7FE99A87C641")
    guid = (ctypes.c_ubyte * 16).from_buffer_copy(folder_id.bytes_le)
    lookup = ctypes.windll.shell32.SHGetKnownFolderPath
    lookup.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_wchar_p)]
    lookup.restype = ctypes.c_int32
    free = ctypes.windll.ole32.CoTaskMemFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = None
    result = ctypes.c_wchar_p()
    try:
        status = lookup(guid, 0, None, ctypes.byref(result))
        if status != 0 or not result.value:
            raise RuntimeError("Windows could not locate your Desktop. Check folder access "
                               f"and try again (0x{status & 0xffffffff:08X}).")
        folder = Path(result.value)
    finally:
        free(result)
    if not folder.is_absolute() or not folder.is_dir():
        raise RuntimeError("Your Desktop is unavailable. Check OneDrive or network access and retry.")
    return folder


def create_desktop_shortcut(
    base_dir: Path | None = None,
    *,
    shortcut_path: Path | None = None,
) -> Path:
    """Create a Windows .lnk shortcut launching Sidekick windowlessly with its dedicated icon."""
    if os.name != "nt":
        raise RuntimeError("Desktop shortcuts are only supported on Windows.")

    root = (base_dir or PROJECT_ROOT).resolve()
    pythonw = resolve_pythonw_executable(root)
    icon_path = root / "static" / "sidekick.ico"

    if shortcut_path is None:
        dest = _desktop_folder() / "EW7 Media Sidekick.lnk"
    else:
        dest = shortcut_path.resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)

    staged = dest.with_name(f".sidekick-{uuid.uuid4().hex}.lnk")
    try:
        _write_shortcut(root, pythonw, icon_path, staged)
        staged.replace(dest)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("Could not save the shortcut. Check Desktop write access and retry.") from exc
    finally:
        staged.unlink(missing_ok=True)
    return dest


def _configure_console_streams() -> None:
    """Emit UTF-8 even when Windows would encode redirected paths as CP1252."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
            except (OSError, ValueError):
                pass


def _write_shortcut(root: Path, pythonw: Path, icon_path: Path, dest: Path) -> None:
    """Write a Windows .lnk shortcut via native COM IShellLinkW + IPersistFile (full UTF-16 Unicode)."""
    if os.name != "nt":
        raise RuntimeError("Desktop shortcuts are only supported on Windows.")

    from ctypes import wintypes

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    def _guid(value: str) -> _GUID:
        return _GUID.from_buffer_copy(uuid.UUID(value).bytes_le)

    def _vtable(com_ptr: ctypes.c_void_p, index: int, restype: Any, *argtypes: Any) -> Any:
        vtbl = ctypes.cast(com_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[index])

    clsid_shell_link = _guid("00021401-0000-0000-C000-000000000046")
    iid_shell_link_w = _guid("000214F9-0000-0000-C000-000000000046")
    iid_persist_file = _guid("0000010b-0000-0000-C000-000000000046")

    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoUninitialize.argtypes = []
    ole32.CoUninitialize.restype = None
    ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(_GUID),
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_GUID),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long

    hr_init = ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
    need_uninit = hr_init in (0, 1)  # S_OK or S_FALSE
    if not need_uninit and hr_init != -2147417850:  # RPC_E_CHANGED_MODE
        raise OSError(f"CoInitializeEx failed (0x{hr_init & 0xFFFFFFFF:08X})")

    shell_link = ctypes.c_void_p()
    persist_file = ctypes.c_void_p()
    try:
        hr = ole32.CoCreateInstance(
            ctypes.byref(clsid_shell_link),
            None,
            1,  # CLSCTX_INPROC_SERVER
            ctypes.byref(iid_shell_link_w),
            ctypes.byref(shell_link),
        )
        if hr < 0 or not shell_link.value:
            raise OSError(f"CoCreateInstance(ShellLink) failed (0x{hr & 0xFFFFFFFF:08X})")

        set_path = _vtable(shell_link, 20, ctypes.c_long, wintypes.LPCWSTR)
        set_args = _vtable(shell_link, 11, ctypes.c_long, wintypes.LPCWSTR)
        set_workdir = _vtable(shell_link, 9, ctypes.c_long, wintypes.LPCWSTR)
        set_desc = _vtable(shell_link, 7, ctypes.c_long, wintypes.LPCWSTR)
        set_icon = _vtable(shell_link, 17, ctypes.c_long, wintypes.LPCWSTR, ctypes.c_int)
        query_if = _vtable(
            shell_link, 0, ctypes.c_long, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)
        )

        for label, result in (
            ("SetPath", set_path(shell_link, str(pythonw))),
            ("SetArguments", set_args(shell_link, "-m app.desktop")),
            ("SetWorkingDirectory", set_workdir(shell_link, str(root))),
            ("SetDescription", set_desc(shell_link, APP_TITLE)),
        ):
            if result < 0:
                raise OSError(f"IShellLinkW::{label} failed (0x{result & 0xFFFFFFFF:08X})")
        if icon_path.is_file():
            hr_icon = set_icon(shell_link, str(icon_path), 0)
            if hr_icon < 0:
                raise OSError(f"IShellLinkW::SetIconLocation failed (0x{hr_icon & 0xFFFFFFFF:08X})")

        hr_qi = query_if(shell_link, ctypes.byref(iid_persist_file), ctypes.byref(persist_file))
        if hr_qi < 0 or not persist_file.value:
            raise OSError(f"QueryInterface(IPersistFile) failed (0x{hr_qi & 0xFFFFFFFF:08X})")

        pf_save = _vtable(persist_file, 6, ctypes.c_long, wintypes.LPCWSTR, wintypes.BOOL)
        hr_save = pf_save(persist_file, str(dest), True)
        if hr_save < 0:
            raise OSError(f"IPersistFile::Save failed (0x{hr_save & 0xFFFFFFFF:08X})")
    finally:
        if persist_file.value:
            _vtable(persist_file, 2, wintypes.ULONG)(persist_file)
        if shell_link.value:
            _vtable(shell_link, 2, wintypes.ULONG)(shell_link)
        if need_uninit:
            ole32.CoUninitialize()

    if not dest.is_file() or not dest.stat().st_size:
        raise RuntimeError("Windows could not save the shortcut. Check Desktop permissions and retry.")


# --------------------------------------------------------------------------
# Single-Instance Named Mutex (Windows)
# --------------------------------------------------------------------------


class SingleInstanceLock:
    """Per-user Windows named mutex preventing duplicate Sidekick instances."""

    def __init__(self, name: str = MUTEX_NAME) -> None:
        self.name = name
        self._handle: int | None = None
        self.already_running = False

    def acquire(self) -> bool:
        """Acquire the mutex; returns True if this process owns it, False if already running."""
        if os.name != "nt":
            return True
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        handle = kernel32.CreateMutexW(None, False, self.name)
        err = ctypes.get_last_error()
        if not handle:
            logger.error("Cannot check for another Sidekick instance (Windows error %s).", err)
            return False
        self._handle = int(handle)
        if err == ERROR_ALREADY_EXISTS:
            self.already_running = True
            self.release()
            return False
        return True

    def release(self) -> None:
        if os.name != "nt" or not self._handle:
            return
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_bool
        try:
            kernel32.CloseHandle(ctypes.c_void_p(self._handle))
        finally:
            self._handle = None


# --------------------------------------------------------------------------
# Graceful CLI Stop (Sends WM_CLOSE to Tray Window -> Clean Uvicorn Shutdown)
# --------------------------------------------------------------------------


def request_graceful_stop(data_dir: Path, *, port: int = DEFAULT_PORT, timeout: float = 6.0) -> bool:
    """Signal only the tray window. Never kill a process identified by a stale PID."""
    if os.name != "nt":
        return False
    user32 = ctypes.windll.user32
    user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    user32.FindWindowW.restype = ctypes.c_void_p
    user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    user32.PostMessageW.restype = ctypes.c_int

    hwnd = user32.FindWindowW(TRAY_WINDOW_CLASS, TRAY_WINDOW_TITLE)
    if not hwnd:
        return False
    from app.config import require_local_storage

    pid_path = data_dir / "sidekick.pid"
    try:
        require_local_storage(data_dir, pid_path)
        pid = pid_path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return False
    owner = ctypes.c_ulong()
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetWindowThreadProcessId.restype = ctypes.c_ulong
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    if not owner.value or str(owner.value) != pid:
        return False
    if not user32.PostMessageW(hwnd, WM_STOP_IF_IDLE, 0, 0):
        return False
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not user32.FindWindowW(TRAY_WINDOW_CLASS, TRAY_WINDOW_TITLE) and not is_server_healthy(
            port=port, timeout=0.4
        ) and not (data_dir / "sidekick.pid").exists():
            return True
        time.sleep(0.2)
    return False


# --------------------------------------------------------------------------
# Background Uvicorn Server Thread
# --------------------------------------------------------------------------


class SidekickServerRunner:
    """Hosts the FastAPI app via Uvicorn on a background thread with clean shutdown hooks."""

    def __init__(self, base_dir: Path, port: int = DEFAULT_PORT) -> None:
        from app.config import ConfigManager
        from app.main import create_app, get_bind_host

        self.base_dir = base_dir.resolve()
        self.port = port
        self.manager = ConfigManager(self.base_dir)
        self.app = create_app(self.manager)
        self.host = get_bind_host(self.manager)
        self.error: BaseException | None = None
        self._server: Any = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        import uvicorn

        class _ThreadedUvicornServer(uvicorn.Server):
            def install_signal_handlers(self) -> None:
                return

        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="info",
            proxy_headers=False,
            access_log=False,
            use_colors=False,
        )
        self._server = _ThreadedUvicornServer(config)

        def _serve() -> None:
            try:
                assert self._server is not None
                self._server.run()
            except BaseException as exc:  # noqa: BLE001
                self.error = exc
                logger.exception("Sidekick server exited with error: %s", exc)

        self._thread = threading.Thread(target=_serve, name="sidekick-uvicorn", daemon=False)
        self._thread.start()

    def is_alive(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def has_active_work(self) -> bool:
        try:
            media_busy = self.app.state.media_engine.has_active_jobs()
            setlist_busy = self.app.state.setlist_engine.has_active_batches()
            return bool(media_busy or setlist_busy or self.app.state.media_engine.updating
                        or self.app.state.active_transfers)
        except Exception:
            return True

    def lan_summary(self) -> str | None:
        from app.routers.settings import get_lan_ipv4_addresses

        pin = getattr(self.app.state, "lan_password", None)
        if not pin:
            return None
        ips = get_lan_ipv4_addresses()
        urls = "\n".join(f"  http://{ip}:{self.port}" for ip in ips) if ips else f"  http://<this-pc-ip>:{self.port}"
        return (
            "Private LAN access is active for this session.\n\n"
            f"Phone / Tablet URL:\n{urls}\n\n"
            f"Username: booth\nPassword: {pin}\n\n"
            "Trusted private church Wi-Fi only. Traffic is unencrypted."
        )

    def status_label(self) -> str:
        try:
            health = self.manager.resolve_media_dirs()
            if not (health.ew7_videos_ok and health.ew7_audio_ok):
                return "Status: Folder Error"
            if health.dev_mode:
                return "Status: DEV MODE (Local Fallback)"
            return "Status: EasyWorship 7 Ready"
        except Exception:
            return "Status: Running"

    def stop(self, timeout: float = 8.0) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)


# --------------------------------------------------------------------------
# Native Win32 System Tray Controller (ctypes — 64-bit Safe)
# --------------------------------------------------------------------------


def _run_windows_tray(runner: SidekickServerRunner, log_path: Path) -> None:
    """Create the native Windows system tray icon and run the Win32 message loop until exit."""
    from ctypes import wintypes

    LRESULT = ctypes.c_ssize_t
    WPARAM = ctypes.c_size_t
    LPARAM = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.UINT),
            ("style", wintypes.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HICON),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HBRUSH),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
            ("hIconSm", wintypes.HICON),
        ]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("hWnd", wintypes.HWND),
            ("uID", wintypes.UINT),
            ("uFlags", wintypes.UINT),
            ("uCallbackMessage", wintypes.UINT),
            ("hIcon", wintypes.HICON),
            ("szTip", wintypes.WCHAR * 128),
            ("dwState", wintypes.DWORD),
            ("dwStateMask", wintypes.DWORD),
            ("szInfo", wintypes.WCHAR * 256),
            ("uVersion", wintypes.UINT),
            ("szInfoTitle", wintypes.WCHAR * 64),
            ("dwInfoFlags", wintypes.DWORD),
        ]

    user32 = ctypes.windll.user32
    shell32 = ctypes.windll.shell32
    kernel32 = ctypes.windll.kernel32

    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    user32.RegisterClassExW.restype = wintypes.ATOM
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.DestroyWindow.restype = wintypes.BOOL
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadIconW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
    user32.LoadIconW.restype = wintypes.HICON
    user32.CreatePopupMenu.argtypes = []
    user32.CreatePopupMenu.restype = wintypes.HMENU
    user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
    user32.AppendMenuW.restype = wintypes.BOOL
    user32.SetMenuDefaultItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
    user32.SetMenuDefaultItem.restype = wintypes.BOOL
    user32.DestroyMenu.argtypes = [wintypes.HMENU]
    user32.DestroyMenu.restype = wintypes.BOOL
    user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.TrackPopupMenu.argtypes = [
        wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, wintypes.HWND, ctypes.c_void_p,
    ]
    user32.TrackPopupMenu.restype = wintypes.BOOL
    user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterWindowMessageW.restype = wintypes.UINT
    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = wintypes.BOOL
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL

    hinstance = kernel32.GetModuleHandleW(None)
    ico_path = runner.base_dir / "static" / "sidekick.ico"
    hicon = None
    if ico_path.is_file():
        hicon = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
    if not hicon:
        hicon = user32.LoadIconW(None, ctypes.c_void_p(IDI_APPLICATION))

    taskbar_created_msg = user32.RegisterWindowMessageW("TaskbarCreated")
    nid_ref: dict[str, Any] = {"nid": None, "last_open": 0.0}

    def _add_tray_icon(hwnd: int) -> None:
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = hicon
        nid.szTip = f"{APP_TITLE} (http://127.0.0.1:{runner.port})"[:127]
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        nid_ref["nid"] = nid

    def _remove_tray_icon() -> None:
        nid = nid_ref.get("nid")
        if nid is not None:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            nid_ref["nid"] = None

    def _show_context_menu(hwnd: int) -> None:
        hmenu = user32.CreatePopupMenu()
        try:
            user32.AppendMenuW(hmenu, MF_STRING, CMD_OPEN, "Open Sidekick")
            user32.SetMenuDefaultItem(hmenu, CMD_OPEN, 0)
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(hmenu, MF_STRING | MF_GRAYED, CMD_STATUS, runner.status_label())
            if runner.lan_summary() is not None:
                user32.AppendMenuW(hmenu, MF_STRING, CMD_LAN_INFO, "Show LAN Login...")
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            auto_flags = MF_STRING | (MF_CHECKED if is_autostart_enabled() else 0)
            user32.AppendMenuW(hmenu, auto_flags, CMD_AUTOSTART, "Start with Windows")
            user32.AppendMenuW(hmenu, MF_STRING, CMD_SHORTCUT, "Create Desktop Shortcut")
            user32.AppendMenuW(hmenu, MF_STRING, CMD_OPEN_DATA, "Open Data Folder")
            user32.AppendMenuW(hmenu, MF_STRING, CMD_VIEW_LOG, "View Log File")
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(hmenu, MF_STRING, CMD_EXIT, "Exit Sidekick")

            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hwnd)
            user32.TrackPopupMenu(
                hmenu,
                TPM_LEFTALIGN | TPM_BOTTOMALIGN | TPM_RIGHTBUTTON,
                pt.x,
                pt.y,
                0,
                hwnd,
                None,
            )
            user32.PostMessageW(hwnd, 0, 0, 0)
        finally:
            user32.DestroyMenu(hmenu)

    def _handle_command(hwnd: int, cmd_id: int) -> None:
        if cmd_id == CMD_OPEN:
            open_sidekick_browser(runner.port)
        elif cmd_id == CMD_LAN_INFO:
            summary = runner.lan_summary()
            if summary:
                show_message_box("LAN Pairing Details", summary, MB_OK | MB_ICONINFORMATION)
        elif cmd_id == CMD_AUTOSTART:
            try:
                currently = is_autostart_enabled()
                new_state = set_autostart_enabled(not currently, base_dir=runner.base_dir)
                msg = (
                    "Sidekick will now start automatically in the system tray when you sign in to Windows."
                    if new_state
                    else "Automatic startup with Windows has been turned off."
                )
                show_message_box(APP_TITLE, msg, MB_OK | MB_ICONINFORMATION)
            except OSError as exc:
                show_message_box(APP_TITLE, f"Could not update Windows startup setting:\n{exc}", MB_OK | MB_ICONERROR)
        elif cmd_id == CMD_SHORTCUT:
            try:
                dest = create_desktop_shortcut(runner.base_dir)
                show_message_box(APP_TITLE, f"Desktop shortcut created:\n{dest}", MB_OK | MB_ICONINFORMATION)
            except Exception as exc:  # noqa: BLE001
                show_message_box(APP_TITLE, f"Could not create Desktop shortcut:\n{exc}", MB_OK | MB_ICONERROR)
        elif cmd_id == CMD_OPEN_DATA:
            runner.manager.ensure_runtime_dirs()
            open_local_path(runner.manager.data_dir)
        elif cmd_id == CMD_VIEW_LOG:
            if not log_path.exists():
                log_path.touch()
            open_local_path(log_path)
        elif cmd_id == CMD_EXIT:
            if runner.has_active_work():
                show_message_box(
                    APP_TITLE,
                    "Sidekick is still working. Wait for the update or job to finish, "
                    "or stop your download or setlist in the browser before exiting.",
                    MB_OK | MB_ICONWARNING,
                )
                return
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    def _wnd_proc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == taskbar_created_msg and taskbar_created_msg != 0:
            _add_tray_icon(hwnd)
            return 0
        if msg == WM_TRAYICON:
            event = lparam & 0xFFFF
            if event in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                now = time.monotonic()
                if now - float(nid_ref["last_open"]) >= 1.2:
                    nid_ref["last_open"] = now
                    open_sidekick_browser(runner.port)
                return 0
            if event in (WM_RBUTTONUP, WM_CONTEXTMENU):
                _show_context_menu(hwnd)
                return 0
        elif msg == WM_COMMAND:
            _handle_command(hwnd, wparam & 0xFFFF)
            return 0
        elif msg == WM_QUERYENDSESSION:
            return 1
        elif msg == WM_STOP_IF_IDLE:
            if not runner.has_active_work():
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            return 0
        elif msg == WM_ENDSESSION and not wparam:
            return 0  # Windows cancelled sign-out.
        elif msg in (WM_CLOSE, WM_ENDSESSION):
            _remove_tray_icon()
            user32.DestroyWindow(hwnd)
            return 0
        elif msg == WM_DESTROY:
            _remove_tray_icon()
            user32.PostQuitMessage(0)
            return 0
        return int(user32.DefWindowProcW(hwnd, msg, wparam, lparam))

    wndproc_cb = WNDPROC(_wnd_proc)
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = wndproc_cb
    wc.hInstance = hinstance
    wc.hIcon = hicon
    wc.hIconSm = hicon
    wc.lpszClassName = TRAY_WINDOW_CLASS
    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(
        0,
        TRAY_WINDOW_CLASS,
        TRAY_WINDOW_TITLE,
        0,
        0,
        0,
        0,
        0,
        None,
        None,
        hinstance,
        None,
    )
    if not hwnd:
        raise RuntimeError("Could not initialize Windows system tray window.")

    _add_tray_icon(hwnd)

    # Watchdog thread: if Uvicorn exits unexpectedly, tear down tray and inform operator
    def _watch_server() -> None:
        while runner.is_alive():
            time.sleep(0.5)
        if runner.error is not None:
            show_message_box(
                APP_TITLE,
                f"Sidekick stopped unexpectedly:\n{runner.error}\n\nCheck log: {log_path}",
                MB_OK | MB_ICONERROR,
            )
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    threading.Thread(target=_watch_server, name="sidekick-tray-watchdog", daemon=True).start()

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
    _remove_tray_icon()


def run_desktop_app(
    *,
    base_dir: Path | None = None,
    port: int = DEFAULT_PORT,
    open_browser: bool = True,
) -> int:
    """Launch Sidekick windowlessly with single-instance protection, tray icon, and graceful shutdown."""
    root = (base_dir or PROJECT_ROOT).resolve()
    data_dir = root / "data"
    try:
        log_path = configure_desktop_logging(data_dir)
    except OSError:
        show_message_box(APP_TITLE, "Check the local data folder and log permissions.", MB_OK | MB_ICONERROR)
        return 1

    lock = SingleInstanceLock(MUTEX_NAME)
    if not lock.acquire():
        if not wait_for_server_ready(port=port, timeout=8.0):
            show_message_box(APP_TITLE, "Could not confirm that Sidekick is running. "
                             "Check the tray and port 8000.", MB_OK | MB_ICONERROR)
            return 1
        if open_browser:
            open_sidekick_browser(port)
        return 0

    if is_server_healthy(port=port, timeout=0.6):
        logger.info("Port %d already serves a healthy Sidekick instance; reopening browser.", port)
        lock.release()
        if open_browser:
            open_sidekick_browser(port)
        return 0

    runner: SidekickServerRunner | None = None
    try:
        runner = SidekickServerRunner(root, port=port)
        write_pid_file(data_dir)
        runner.start()

        ready = wait_for_server_ready(
            port=port,
            timeout=15.0,
            abort_check=lambda: runner is not None and not runner.is_alive(),
        )
        if not ready:
            detail = (
                str(runner.error)
                if runner.error is not None
                else f"Port {port} may already be used by another program."
            )
            logger.error("Sidekick failed to become ready: %s", detail)
            show_message_box(
                APP_TITLE,
                f"EasyWorship 7 Media Sidekick could not start on http://127.0.0.1:{port}.\n\n"
                f"Reason: {detail}\n\n"
                f"Log file: {log_path}",
                MB_OK | MB_ICONERROR,
            )
            return 1

        if open_browser:
            open_sidekick_browser(port)

        if os.name == "nt":
            _run_windows_tray(runner, log_path)
        else:
            while runner.is_alive():
                time.sleep(0.5)
        return 0
    except BaseException as exc:  # noqa: BLE001
        logger.exception("Fatal desktop startup error: %s", exc)
        show_message_box(
            APP_TITLE,
            f"EasyWorship 7 Media Sidekick encountered a startup error:\n\n{exc}\n\n"
            f"Log file: {log_path}",
            MB_OK | MB_ICONERROR,
        )
        return 1
    finally:
        if runner is not None:
            runner.stop(timeout=8.0)
        remove_pid_file(data_dir, expected_pid=os.getpid())
        lock.release()


def main(argv: list[str] | None = None) -> int:
    _configure_console_streams()
    parser = argparse.ArgumentParser(description="EasyWorship 7 Media Sidekick Desktop Host")
    parser.add_argument("--base-dir", type=Path, default=None, help="Installation root directory.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Local TCP port (default: 8000).")
    parser.add_argument("--no-browser", action="store_true", help="Start in system tray without opening browser.")
    parser.add_argument("--stop", action="store_true", help="Gracefully stop a running Sidekick desktop instance.")
    parser.add_argument("--create-shortcut", action="store_true", help="Create a Windows Desktop shortcut.")
    parser.add_argument("--enable-autostart", action="store_true", help="Enable Start with Windows.")
    parser.add_argument("--disable-autostart", action="store_true", help="Disable Start with Windows.")
    args = parser.parse_args(argv)

    root = (args.base_dir or PROJECT_ROOT).resolve()

    if args.stop:
        stopped = request_graceful_stop(root / "data", port=args.port)
        if not stopped:
            print("Stop not confirmed. Check the system tray and wait for active jobs before upgrading.")
            return 1
        print("[OK] Sidekick stopped cleanly.")
        return 0
    if args.create_shortcut:
        try:
            dest = create_desktop_shortcut(root)
        except (RuntimeError, OSError) as exc:
            print(f"[ERROR] {exc} You can still run start_sidekick.bat.", file=sys.stderr)
            return 1
        print(f"[OK] Desktop shortcut created at: {dest}")
        return 0
    if args.enable_autostart:
        set_autostart_enabled(True, base_dir=root)
        print("[OK] Start with Windows enabled.")
        return 0
    if args.disable_autostart:
        set_autostart_enabled(False, base_dir=root)
        print("[OK] Start with Windows disabled.")
        return 0

    return run_desktop_app(base_dir=root, port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
