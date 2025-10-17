import os
import ctypes
from ctypes import wintypes
from typing import Optional

from .settings import logger

# Win32 API bindings
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
user32 = ctypes.WinDLL('user32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)

# SetThreadExecutionState flags
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_AWAYMODE_REQUIRED = 0x00000040

# SendInput structures
ULONG_PTR = ctypes.POINTER(ctypes.c_ulong)

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', ctypes.c_long),
                ('dy', ctypes.c_long),
                ('mouseData', ctypes.c_ulong),
                ('dwFlags', ctypes.c_ulong),
                ('time', ctypes.c_ulong),
                ('dwExtraInfo', ULONG_PTR)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', ctypes.c_ushort),
                ('wScan', ctypes.c_ushort),
                ('dwFlags', ctypes.c_ulong),
                ('time', ctypes.c_ulong),
                ('dwExtraInfo', ULONG_PTR)]

class INPUT_UNION(ctypes.Union):
    _fields_ = [('mi', MOUSEINPUT),
                ('ki', KEYBDINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [('type', ctypes.c_ulong),
                ('union', INPUT_UNION)]

LPINPUT = ctypes.POINTER(INPUT)

SetThreadExecutionState = kernel32.SetThreadExecutionState
SetThreadExecutionState.argtypes = [ctypes.c_uint]
SetThreadExecutionState.restype = ctypes.c_uint

GetLastInputInfo = user32.GetLastInputInfo
GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
GetLastInputInfo.restype = ctypes.c_bool

SendInput = user32.SendInput
SendInput.argtypes = [ctypes.c_uint, LPINPUT, ctypes.c_int]
SendInput.restype = ctypes.c_uint

GetForegroundWindow = user32.GetForegroundWindow
GetForegroundWindow.argtypes = []
GetForegroundWindow.restype = wintypes.HWND

GetWindowThreadProcessId = user32.GetWindowThreadProcessId
GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
GetWindowThreadProcessId.restype = wintypes.DWORD

OpenProcess = kernel32.OpenProcess
OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
OpenProcess.restype = wintypes.HANDLE

GetModuleFileNameExW = psapi.GetModuleFileNameExW
GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD]
GetModuleFileNameExW.restype = wintypes.DWORD

CloseHandle = kernel32.CloseHandle

# SYSTEM_POWER_STATUS
class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("Reserved1", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]
GetSystemPowerStatus = kernel32.GetSystemPowerStatus
GetSystemPowerStatus.argtypes = [ctypes.POINTER(SYSTEM_POWER_STATUS)]
GetSystemPowerStatus.restype = ctypes.c_bool

# Helpers

def ms_since_last_input() -> int:
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not GetLastInputInfo(ctypes.byref(li)):
        return 0
    tick = ctypes.windll.kernel32.GetTickCount()
    return int(tick - li.dwTime)


def prevent_sleep(on_ac: bool):
    from .state import cfg  # avoid cycles in type checking
    flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    if on_ac and cfg and cfg.get("send_away_mode_on_ac", True):
        flags |= ES_AWAYMODE_REQUIRED
    res = SetThreadExecutionState(flags)
    if res == 0:
        logger.warning("SetThreadExecutionState returned 0 (failure)")
    else:
        logger.debug("Asserted execution state: %s", hex(flags))


def get_battery_percent() -> Optional[int]:
    sps = SYSTEM_POWER_STATUS()
    if GetSystemPowerStatus(ctypes.byref(sps)):
        val = int(sps.BatteryLifePercent)
        if val <= 100:
            return val
    return None


def is_on_ac_power() -> bool:
    sps = SYSTEM_POWER_STATUS()
    if GetSystemPowerStatus(ctypes.byref(sps)):
        return sps.ACLineStatus == 1
    return False


def get_foreground_process_name() -> Optional[str]:
    hwnd = GetForegroundWindow()
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    _ = GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    process_handle = OpenProcess(0x0410, False, pid.value)
    if not process_handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        r = GetModuleFileNameExW(process_handle, None, buf, 1024)
        if r:
            full = buf.value
            return os.path.basename(full).upper()
    finally:
        CloseHandle(process_handle)
    return None


def send_shift_tap():
    INPUT_KEYBOARD = 1
    KEYEVENTF_KEYUP = 0x0002
    VK_SHIFT = 0x10

    inputs = (INPUT * 2)()
    inputs[0].type = INPUT_KEYBOARD
    inputs[0].union.ki = KEYBDINPUT(wVk=VK_SHIFT, wScan=0, dwFlags=0, time=0, dwExtraInfo=None)
    inputs[1].type = INPUT_KEYBOARD
    inputs[1].union.ki = KEYBDINPUT(wVk=VK_SHIFT, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)

    n = SendInput(2, ctypes.byref(inputs), ctypes.sizeof(INPUT))
    logger.info("Shift tap: SendInput returned %d", n)


def send_mouse_jitter():
    INPUT_MOUSE = 0
    MOUSEEVENTF_MOVE = 0x0001

    inputs = (INPUT * 2)()
    inputs[0].type = INPUT_MOUSE
    inputs[0].union.mi = MOUSEINPUT(dx=1, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_MOVE, time=0, dwExtraInfo=None)
    inputs[1].type = INPUT_MOUSE
    inputs[1].union.mi = MOUSEINPUT(dx=-1, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_MOVE, time=0, dwExtraInfo=None)

    n = SendInput(2, ctypes.byref(inputs), ctypes.sizeof(INPUT))
    logger.info("Mouse jitter: SendInput returned %d", n)
