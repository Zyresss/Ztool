"""Windows icon helpers: check that a file has an icon, and draw it in Tk."""
import base64
import ctypes
import os
import struct
import zlib
from ctypes import wintypes

SYSTEM_DIR = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
# Generic "application" icon, for programs that do not contain one.
GENERIC_APP_ICON = f"{os.path.join(SYSTEM_DIR, 'shell32.dll')},2"
# Batch files never contain an icon, so they borrow the console one.
CONSOLE_ICON = f"{os.path.join(SYSTEM_DIR, 'cmd.exe')},0"

ICON_EXTENSIONS = {".ico", ".exe", ".dll"}
SCRIPT_EXTENSIONS = {".bat", ".cmd"}

_shell32 = ctypes.WinDLL("shell32")
_user32 = ctypes.WinDLL("user32")
_gdi32 = ctypes.WinDLL("gdi32")


class _ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
        ("palette", wintypes.DWORD * 3),
    ]


_shell32.ExtractIconExW.argtypes = [
    wintypes.LPCWSTR, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT,
]
_shell32.ExtractIconExW.restype = wintypes.UINT
_user32.PrivateExtractIconsW.argtypes = [
    wintypes.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.POINTER(wintypes.HICON), ctypes.POINTER(wintypes.UINT),
    wintypes.UINT, wintypes.UINT,
]
_user32.PrivateExtractIconsW.restype = wintypes.UINT
_user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(_ICONINFO)]
_user32.GetIconInfo.restype = wintypes.BOOL
_user32.DestroyIcon.argtypes = [wintypes.HICON]
_user32.GetDC.argtypes = [wintypes.HWND]
_user32.GetDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_gdi32.GetDIBits.argtypes = [
    wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT,
]


def has_icon(path: str) -> bool:
    """True if Windows can read at least one icon from an .ico/.exe/.dll file."""
    if os.path.splitext(path)[1].lower() not in ICON_EXTENSIONS or not os.path.isfile(path):
        return False
    return _shell32.ExtractIconExW(path, -1, None, None, 0) > 0


def choose_icon_value(exe_path: str, icon_path: str) -> str:
    """Pick the registry `Icon` value: custom icon, then app icon, then a generic one."""
    # The index is always written: without it, a comma in the path is misread.
    for candidate in (icon_path, exe_path):
        if candidate:
            candidate = os.path.normpath(candidate)
            if has_icon(candidate):
                return f"{candidate},0"

    if os.path.splitext(exe_path)[1].lower() in SCRIPT_EXTENSIONS:
        return CONSOLE_ICON
    return GENERIC_APP_ICON


def icon_png(icon_value: str, size: int = 16) -> bytes | None:
    """Render a `path,index` icon as base64 PNG data usable by tk.PhotoImage."""
    path, _, index = icon_value.rpartition(",")
    hicon = wintypes.HICON()
    icon_id = wintypes.UINT()
    found = _user32.PrivateExtractIconsW(
        path, int(index), size, size, ctypes.byref(hicon), ctypes.byref(icon_id), 1, 0
    )
    if found in (0, 0xFFFFFFFF) or not hicon:
        return None

    try:
        info = _ICONINFO()
        if not _user32.GetIconInfo(hicon, ctypes.byref(info)):
            return None
        try:
            if not info.hbmColor:
                return None
            color = _read_bitmap(info.hbmColor, size)
            mask = _read_bitmap(info.hbmMask, size)
        finally:
            for bitmap in (info.hbmColor, info.hbmMask):
                if bitmap:
                    _gdi32.DeleteObject(bitmap)
    finally:
        _user32.DestroyIcon(hicon)

    # Old icons have no alpha channel; their transparency lives in the mask.
    use_mask = not any(color[3::4])
    rgba = bytearray(len(color))
    rgba[0::4], rgba[1::4], rgba[2::4] = color[2::4], color[1::4], color[0::4]
    rgba[3::4] = bytes(0 if m else 255 for m in mask[0::4]) if use_mask else color[3::4]
    return base64.b64encode(_encode_png(bytes(rgba), size))


def _read_bitmap(bitmap: int, size: int) -> bytes:
    header = _BITMAPINFOHEADER(
        biSize=40, biWidth=size, biHeight=-size, biPlanes=1, biBitCount=32
    )
    pixels = ctypes.create_string_buffer(size * size * 4)
    dc = _user32.GetDC(None)
    try:
        _gdi32.GetDIBits(dc, bitmap, 0, size, pixels, ctypes.byref(header), 0)
    finally:
        _user32.ReleaseDC(None, dc)
    return pixels.raw


def _encode_png(rgba: bytes, size: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        checksum = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)

    stride = size * 4
    rows = b"".join(b"\0" + rgba[y * stride:(y + 1) * stride] for y in range(size))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
