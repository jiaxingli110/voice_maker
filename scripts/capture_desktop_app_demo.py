import argparse
import ctypes
import subprocess
import time
from ctypes import wintypes
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CAPTURE_DIR = ROOT / "video_outputs" / "desktop_app_demo" / "edit" / "capture"
GENERATED_DIR = ROOT / "video_outputs" / "desktop_app_demo" / "generated"
WINDOW_TITLE = "个人声音生成器"
DEMO_TEXT = "你好，这是由个人声音生成器合成的一段演示语音。"

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

kernel32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
user32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
user32.SetClipboardData.restype = wintypes.HANDLE

SW_RESTORE = 9
WM_CLOSE = 0x0010
KEYEVENTF_KEYUP = 0x0002
VK_CONTROL = 0x11
VK_A = 0x41
VK_V = 0x56
VK_RETURN = 0x0D


def find_window():
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                if buffer.value == WINDOW_TITLE:
                    found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        raise RuntimeError(f"Window not found: {WINDOW_TITLE}")
    return found[0]


def focus_window(hwnd):
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetWindowPos(hwnd, 0, 120, 80, 1180, 1000, 0x0040)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)


def click(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.25)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    user32.mouse_event(0x0004, 0, 0, 0, 0)


def key(vk):
    user32.keybd_event(vk, 0, 0, 0)
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)


def chord(modifier, vk):
    user32.keybd_event(modifier, 0, 0, 0)
    key(vk)
    user32.keybd_event(modifier, 0, KEYEVENTF_KEYUP, 0)


def set_clipboard(text):
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    encoded = text.encode("utf-16-le") + b"\x00\x00"
    if not user32.OpenClipboard(None):
        raise RuntimeError("Unable to open clipboard")
    try:
        user32.EmptyClipboard()
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        pointer = kernel32.GlobalLock(handle)
        ctypes.memmove(pointer, encoded, len(encoded))
        kernel32.GlobalUnlock(handle)
        user32.SetClipboardData(CF_UNICODETEXT, handle)
    finally:
        user32.CloseClipboard()


def replace_focused_text(text):
    chord(VK_CONTROL, VK_A)
    set_clipboard(text)
    chord(VK_CONTROL, VK_V)


def start_capture(name):
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
    output = CAPTURE_DIR / name
    command = [
        "ffmpeg", "-y", "-f", "gdigrab", "-framerate", "30",
        "-i", f"title={WINDOW_TITLE}",
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        str(output),
    ]
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(2)
    return process, output


def stop_capture(process):
    if process.stdin:
        process.stdin.write(b"q\n")
        process.stdin.flush()
    process.wait(timeout=20)


def capture_intro():
    hwnd = find_window()
    focus_window(hwnd)
    process, output = start_capture("01-intro-role-entry.mp4")
    try:
        time.sleep(3)
        click(232, 188)  # Role Management tab.
        time.sleep(6)
        click(172, 188)  # Generate Speech tab.
        time.sleep(3)
        click(520, 360)  # Output directory entry.
        replace_focused_text(str(GENERATED_DIR))
        time.sleep(2)
        click(500, 500)  # Text box.
        replace_focused_text(DEMO_TEXT)
        time.sleep(5)
    finally:
        stop_capture(process)
    print(output)


def capture_generation():
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    before = {path.resolve() for path in GENERATED_DIR.glob("*.wav")}
    hwnd = find_window()
    focus_window(hwnd)
    process, output = start_capture("02-real-generation.mp4")
    generated = None
    try:
        time.sleep(2)
        click(1025, 991)  # Generate Speech button at the fixed window position.
        deadline = time.time() + 600
        while time.time() < deadline:
            candidates = [path for path in GENERATED_DIR.glob("*.wav") if path.resolve() not in before]
            if candidates:
                generated = max(candidates, key=lambda path: path.stat().st_mtime)
                break
            time.sleep(1)
        if generated is None:
            raise TimeoutError("No new WAV was generated within 10 minutes")
        time.sleep(4)
        key(VK_RETURN)  # Close the completion dialog.
        time.sleep(5)
    finally:
        stop_capture(process)
    (CAPTURE_DIR / "generated_wav.txt").write_text(str(generated), encoding="utf-8")
    print(output)
    print(generated)


def capture_playback():
    hwnd = find_window()
    focus_window(hwnd)
    process, output = start_capture("03-playback-click.mp4")
    try:
        time.sleep(3)
        click(1114, 991)  # Playback Result button.
        time.sleep(9)
    finally:
        stop_capture(process)
    print(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("intro", "generation", "playback"))
    args = parser.parse_args()
    if args.mode == "intro":
        capture_intro()
    elif args.mode == "generation":
        capture_generation()
    else:
        capture_playback()


if __name__ == "__main__":
    main()
