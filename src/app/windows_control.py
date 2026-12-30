"""Windows session detection and launch/lock helpers for the SYSTEM agent."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import logging
import os
import subprocess

LOG = logging.getLogger(__name__)
IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:
    wts = ctypes.WinDLL("wtsapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    userenv = ctypes.WinDLL("userenv", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    class WTSSession(ctypes.Structure):
        _fields_ = [
            ("SessionId", wintypes.DWORD),
            ("pWinStationName", wintypes.LPWSTR),
            ("State", ctypes.c_int),
        ]

    class WTSInfoExLevel1(ctypes.Structure):
        _fields_ = [
            ("SessionId", wintypes.DWORD),
            ("SessionState", ctypes.c_int),
            ("SessionFlags", ctypes.c_int),
            ("WinStationName", wintypes.WCHAR * 33),
            ("UserName", wintypes.WCHAR * 21),
            ("DomainName", wintypes.WCHAR * 18),
            ("LogonTime", ctypes.c_longlong),
            ("ConnectTime", ctypes.c_longlong),
            ("DisconnectTime", ctypes.c_longlong),
            ("LastInputTime", ctypes.c_longlong),
            ("CurrentTime", ctypes.c_longlong),
            ("IncomingBytes", wintypes.DWORD),
            ("OutgoingBytes", wintypes.DWORD),
            ("IncomingFrames", wintypes.DWORD),
            ("OutgoingFrames", wintypes.DWORD),
            ("IncomingCompressedBytes", wintypes.DWORD),
            ("OutgoingCompressedBytes", wintypes.DWORD),
        ]

    class WTSInfoEx(ctypes.Structure):
        _fields_ = [("Level", wintypes.DWORD), ("Data", WTSInfoExLevel1)]

    class STARTUPINFO(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("lpReserved", wintypes.LPWSTR),
            ("lpDesktop", wintypes.LPWSTR),
            ("lpTitle", wintypes.LPWSTR),
            ("dwX", wintypes.DWORD),
            ("dwY", wintypes.DWORD),
            ("dwXSize", wintypes.DWORD),
            ("dwYSize", wintypes.DWORD),
            ("dwXCountChars", wintypes.DWORD),
            ("dwYCountChars", wintypes.DWORD),
            ("dwFillAttribute", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("wShowWindow", wintypes.WORD),
            ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.POINTER(ctypes.c_byte)),
            ("hStdInput", wintypes.HANDLE),
            ("hStdOutput", wintypes.HANDLE),
            ("hStdError", wintypes.HANDLE),
        ]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("hProcess", wintypes.HANDLE),
            ("hThread", wintypes.HANDLE),
            ("dwProcessId", wintypes.DWORD),
            ("dwThreadId", wintypes.DWORD),
        ]

    class WTSProcessInfo(ctypes.Structure):
        _fields_ = [
            ("SessionId", wintypes.DWORD),
            ("ProcessId", wintypes.DWORD),
            ("pProcessName", wintypes.LPWSTR),
            ("pUserSid", ctypes.c_void_p),
        ]

    class LUID(ctypes.Structure):
        _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", ctypes.c_long)]

    class LUID_AND_ATTRIBUTES(ctypes.Structure):
        _fields_ = [("Luid", LUID), ("Attributes", wintypes.DWORD)]

    class TOKEN_PRIVILEGES(ctypes.Structure):
        _fields_ = [
            ("PrivilegeCount", wintypes.DWORD),
            ("Privileges", LUID_AND_ATTRIBUTES * 1),
        ]

    wts.WTSEnumerateSessionsW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(WTSSession)),
        ctypes.POINTER(wintypes.DWORD),
    )
    wts.WTSEnumerateSessionsW.restype = wintypes.BOOL
    wts.WTSQuerySessionInformationW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.DWORD),
    )
    wts.WTSQuerySessionInformationW.restype = wintypes.BOOL
    wts.WTSFreeMemory.argtypes = (ctypes.c_void_p,)
    wts.WTSQueryUserToken.argtypes = (wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE))
    wts.WTSQueryUserToken.restype = wintypes.BOOL
    wts.WTSEnumerateProcessesW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(WTSProcessInfo)),
        ctypes.POINTER(wintypes.DWORD),
    )
    wts.WTSEnumerateProcessesW.restype = wintypes.BOOL
    wts.WTSDisconnectSession.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.BOOL,
    )
    wts.WTSDisconnectSession.restype = wintypes.BOOL

    advapi.CreateProcessAsUserW.argtypes = (
        wintypes.HANDLE,
        wintypes.LPCWSTR,
        wintypes.LPWSTR,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        ctypes.POINTER(STARTUPINFO),
        ctypes.POINTER(PROCESS_INFORMATION),
    )
    advapi.CreateProcessAsUserW.restype = wintypes.BOOL
    advapi.OpenProcessToken.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.HANDLE),
    )
    advapi.OpenProcessToken.restype = wintypes.BOOL
    advapi.LookupPrivilegeValueW.argtypes = (
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        ctypes.POINTER(LUID),
    )
    advapi.LookupPrivilegeValueW.restype = wintypes.BOOL
    advapi.AdjustTokenPrivileges.argtypes = (
        wintypes.HANDLE,
        wintypes.BOOL,
        ctypes.POINTER(TOKEN_PRIVILEGES),
        wintypes.DWORD,
        ctypes.c_void_p,
        ctypes.c_void_p,
    )
    advapi.AdjustTokenPrivileges.restype = wintypes.BOOL

    userenv.CreateEnvironmentBlock.argtypes = (
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.HANDLE,
        wintypes.BOOL,
    )
    userenv.CreateEnvironmentBlock.restype = wintypes.BOOL
    userenv.DestroyEnvironmentBlock.argtypes = (ctypes.c_void_p,)
    userenv.DestroyEnvironmentBlock.restype = wintypes.BOOL
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel.TerminateProcess.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    user32.LockWorkStation.argtypes = ()
    user32.LockWorkStation.restype = wintypes.BOOL


def _short_user(username: str) -> str:
    return str(username).rsplit("\\", 1)[-1].casefold().strip()


def enable_session_privilege() -> bool:
    if not IS_WINDOWS:
        return False
    token = wintypes.HANDLE()
    TOKEN_ADJUST_PRIVILEGES = 0x20
    TOKEN_QUERY = 0x8
    SE_PRIVILEGE_ENABLED = 0x2
    if not advapi.OpenProcessToken(
        kernel.GetCurrentProcess(),
        TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
        ctypes.byref(token),
    ):
        return False
    try:
        luid = LUID()
        if not advapi.LookupPrivilegeValueW(None, "SeTcbPrivilege", ctypes.byref(luid)):
            return False
        privileges = TOKEN_PRIVILEGES(
            1, (LUID_AND_ATTRIBUTES(luid, SE_PRIVILEGE_ENABLED),)
        )
        ctypes.set_last_error(0)
        ok = advapi.AdjustTokenPrivileges(
            token, False, ctypes.byref(privileges), 0, None, None
        )
        return bool(ok) and ctypes.get_last_error() == 0
    finally:
        kernel.CloseHandle(token)


def _query_string(session_id: int, info_class: int) -> str:
    buf = ctypes.c_void_p()
    length = wintypes.DWORD()
    if not wts.WTSQuerySessionInformationW(
        None, session_id, info_class, ctypes.byref(buf), ctypes.byref(length)
    ):
        return ""
    try:
        return ctypes.wstring_at(buf).split("\x00", 1)[0] if length.value else ""
    finally:
        wts.WTSFreeMemory(buf)


def _query_locked(session_id: int) -> bool | None:
    """Return True when locked, False when unlocked, None when Windows cannot tell."""
    buf = ctypes.c_void_p()
    length = wintypes.DWORD()
    if not wts.WTSQuerySessionInformationW(
        None, session_id, 25, ctypes.byref(buf), ctypes.byref(length)
    ):
        return None
    try:
        if length.value < ctypes.sizeof(WTSInfoEx):
            return None
        info = ctypes.cast(buf, ctypes.POINTER(WTSInfoEx)).contents
        if info.Level != 1 or info.Data.SessionFlags not in (0, 1):
            return None
        # WTSINFOEX_LEVEL1: 0 = locked, 1 = unlocked.
        return info.Data.SessionFlags == 0
    finally:
        wts.WTSFreeMemory(buf)


def find_child_session(child_username: str) -> dict | None:
    """Find the child's currently active local/remote desktop session."""
    if not IS_WINDOWS:
        return None
    sessions = ctypes.POINTER(WTSSession)()
    count = wintypes.DWORD()
    if not wts.WTSEnumerateSessionsW(
        None, 0, 1, ctypes.byref(sessions), ctypes.byref(count)
    ):
        LOG.warning("WTSEnumerateSessions failed: %s", ctypes.get_last_error())
        return None
    try:
        for index in range(count.value):
            session = sessions[index]
            if session.State != 0:  # WTSActive
                continue
            username = _query_string(session.SessionId, 5)  # WTSUserName
            if _short_user(username) != _short_user(child_username):
                continue
            locked = _query_locked(session.SessionId)
            return {
                "session_id": int(session.SessionId),
                "username": username,
                "locked": locked,
                # Unknown never counts as usage. This deliberately fails safe.
                "unlocked": locked is False,
            }
        return None
    finally:
        wts.WTSFreeMemory(sessions)


def spawn_in_session(session_id: int, executable: str, argument: str) -> bool:
    if not IS_WINDOWS:
        return False
    token = wintypes.HANDLE()
    if not wts.WTSQueryUserToken(session_id, ctypes.byref(token)):
        LOG.error("WTSQueryUserToken(%s) failed: %s", session_id, ctypes.get_last_error())
        return False
    try:
        startup = STARTUPINFO()
        startup.cb = ctypes.sizeof(STARTUPINFO)
        startup.lpDesktop = "winsta0\\default"
        process = PROCESS_INFORMATION()
        command_line = ctypes.create_unicode_buffer(f'"{executable}" {argument}')
        environment = ctypes.c_void_p()
        has_environment = bool(
            userenv.CreateEnvironmentBlock(ctypes.byref(environment), token, False)
        )
        try:
            flags = 0x00000400 if has_environment else 0  # CREATE_UNICODE_ENVIRONMENT
            ok = advapi.CreateProcessAsUserW(
                token,
                executable,
                command_line,
                None,
                None,
                False,
                flags,
                environment if has_environment else None,
                os.path.dirname(executable),
                ctypes.byref(startup),
                ctypes.byref(process),
            )
            if not ok:
                LOG.error("CreateProcessAsUser failed: %s", ctypes.get_last_error())
                return False
            kernel.CloseHandle(process.hThread)
            kernel.CloseHandle(process.hProcess)
            return True
        finally:
            if has_environment:
                userenv.DestroyEnvironmentBlock(environment)
    finally:
        kernel.CloseHandle(token)


def start_timer(session_id: int, host_exe: str) -> bool:
    return spawn_in_session(session_id, host_exe, "--timer")


def lock_session(session_id: int, host_exe: str) -> bool:
    if spawn_in_session(session_id, host_exe, "--lock"):
        return True
    if IS_WINDOWS and wts.WTSDisconnectSession(None, session_id, False):
        return True
    return False


def terminate_timer_processes(session_id: int, host_exe: str) -> int:
    """Terminate stale timer host instances in the child's session only."""
    if not IS_WINDOWS:
        return 0
    expected_name = os.path.basename(host_exe).casefold()
    processes = ctypes.POINTER(WTSProcessInfo)()
    count = wintypes.DWORD()
    if not wts.WTSEnumerateProcessesW(
        None, 0, 1, ctypes.byref(processes), ctypes.byref(count)
    ):
        return 0
    killed = 0
    PROCESS_TERMINATE = 0x0001
    try:
        for index in range(count.value):
            item = processes[index]
            name = (item.pProcessName or "").casefold()
            if int(item.SessionId) != int(session_id) or name != expected_name:
                continue
            handle = kernel.OpenProcess(PROCESS_TERMINATE, False, item.ProcessId)
            if handle:
                try:
                    if kernel.TerminateProcess(handle, 0):
                        killed += 1
                finally:
                    kernel.CloseHandle(handle)
    finally:
        wts.WTSFreeMemory(processes)
    return killed


def shutdown_computer() -> bool:
    if not IS_WINDOWS:
        return False
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        [
            "shutdown.exe",
            "/s",
            "/f",
            "/t",
            "60",
            "/c",
            "Family Time Guard: komputer zostanie wyłączony za 60 sekund.",
        ],
        capture_output=True,
        text=True,
        creationflags=creation_flags,
        timeout=15,
    )
    if result.returncode:
        LOG.error("Shutdown request failed: %s", result.stderr[:300])
        return False
    return True


def lock_current_desktop() -> bool:
    return bool(IS_WINDOWS and user32.LockWorkStation())
