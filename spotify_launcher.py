import asyncio
import ctypes
import ctypes.wintypes as wt
import json
import random
import re
import subprocess
import threading
import time
import urllib.request

import websockets

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32

VK_MEDIA_STOP = 0xB2
KEYEVENTF_KEYUP = 0x0002
LSFW_LOCK = 1
LSFW_UNLOCK = 2
SW_SHOWMINNOACTIVE = 7

WS_PORT = 48765

# Cache playlist_id -> list of track IDs
_TRACK_CACHE: dict[str, list[str]] = {}
_LAUNCH_SEQ = 0
_LAUNCH_LOCK = threading.Lock()

# WebSocket bridge state
_WS_CLIENTS: set = set()
_WS_LOOP: asyncio.AbstractEventLoop | None = None
_BRIDGE_STARTED = False


def start_spicetify_bridge() -> None:
    """Start local WebSocket server on 127.0.0.1:48765 for the Spicetify extension."""
    global _BRIDGE_STARTED
    if _BRIDGE_STARTED:
        return
    _BRIDGE_STARTED = True

    async def _handler(websocket):
        _WS_CLIENTS.add(websocket)
        try:
            async for _ in websocket:
                pass
        except Exception:
            pass
        finally:
            _WS_CLIENTS.discard(websocket)

    async def _serve():
        async with websockets.serve(_handler, "127.0.0.1", WS_PORT):
            await asyncio.Future()

    def _thread_main():
        global _WS_LOOP
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        _WS_LOOP = loop
        try:
            loop.run_until_complete(_serve())
        except Exception:
            pass

    threading.Thread(target=_thread_main, daemon=True).start()


def _send_via_spicetify(playlist_uri: str, track_uri: str | None = None) -> bool:
    """Send a playUri command to any connected Spicetify client. Returns True if sent."""
    if not _WS_CLIENTS or not _WS_LOOP:
        return False
    msg = {"uri": playlist_uri}
    if track_uri:
        msg["trackUri"] = track_uri
    payload = json.dumps(msg)
    sent = False
    for ws in list(_WS_CLIENTS):
        try:
            asyncio.run_coroutine_threadsafe(ws.send(payload), _WS_LOOP)
            sent = True
        except Exception:
            _WS_CLIENTS.discard(ws)
    return sent


def extract_playlist_id(url_or_uri: str) -> str | None:
    s = (url_or_uri or "").strip()
    if not s:
        return None
    if s.startswith("spotify:playlist:"):
        return s.split(":")[2].split("?")[0]
    m = re.search(r"open\.spotify\.com/playlist/([A-Za-z0-9]+)", s)
    if m:
        return m.group(1)
    return None


def get_playlist_tracks(playlist_id: str) -> list[str]:
    if playlist_id in _TRACK_CACHE:
        return _TRACK_CACHE[playlist_id]
    url = f"https://open.spotify.com/embed/playlist/{playlist_id}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "ignore")
        tracks = list(dict.fromkeys(re.findall(r"spotify:track:([A-Za-z0-9]+)", html)))
        if tracks:
            _TRACK_CACHE[playlist_id] = tracks
        return tracks
    except Exception:
        return []


def _get_spotify_pids() -> set[int]:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq Spotify.exe", "/FO", "CSV", "/NH"],
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        pids = set()
        for line in out.strip().splitlines():
            parts = [p.strip('"') for p in line.split(",")]
            if len(parts) >= 2 and parts[1].isdigit():
                pids.add(int(parts[1]))
        return pids
    except Exception:
        return set()


def _hide_new_spotify_windows(known_pids: set[int], duration: float = 1.0, seq: int = 0) -> None:
    deadline = time.monotonic() + duration

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def _enum_cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in known_pids:
                user32.ShowWindow(hwnd, SW_SHOWMINNOACTIVE)
        return True

    while time.monotonic() < deadline and _LAUNCH_SEQ == seq:
        user32.EnumWindows(_enum_cb, 0)
        time.sleep(0.015)


def _open_uri_hidden(uri: str) -> None:
    class SHELLEXECUTEINFOW(ctypes.Structure):
        _fields_ = [
            ("cbSize",         wt.DWORD),
            ("fMask",          wt.ULONG),
            ("hwnd",           wt.HWND),
            ("lpVerb",         wt.LPCWSTR),
            ("lpFile",         wt.LPCWSTR),
            ("lpParameters",   wt.LPCWSTR),
            ("lpDirectory",    wt.LPCWSTR),
            ("nShow",          ctypes.c_int),
            ("hInstApp",       wt.HINSTANCE),
            ("lpIDList",       ctypes.c_void_p),
            ("lpClass",        wt.LPCWSTR),
            ("hkeyClass",      wt.HKEY),
            ("dwHotKey",       wt.DWORD),
            ("hIconOrMonitor", wt.HANDLE),
            ("hProcess",       wt.HANDLE),
        ]

    sei = SHELLEXECUTEINFOW()
    sei.cbSize = ctypes.sizeof(sei)
    sei.fMask  = 0x00000040
    sei.lpVerb = "open"
    sei.lpFile = uri
    sei.nShow  = SW_SHOWMINNOACTIVE
    shell32.ShellExecuteExW(ctypes.byref(sei))


def launch_playlist(url_or_uri: str, auto_play: bool = True, restore_focus: bool = True) -> None:
    playlist_id = extract_playlist_id(url_or_uri)
    if not playlist_id:
        return

    def _run():
        global _LAUNCH_SEQ
        with _LAUNCH_LOCK:
            _LAUNCH_SEQ += 1
            my_seq = _LAUNCH_SEQ

        tracks = get_playlist_tracks(playlist_id)
        if _LAUNCH_SEQ != my_seq:
            return

        track_id = random.choice(tracks) if tracks else None
        playlist_uri = f"spotify:playlist:{playlist_id}"
        track_uri = f"spotify:track:{track_id}" if track_id else None

        # Primary path: Spicetify local WebSocket bridge (instant, 0 flashes, random track)
        if _send_via_spicetify(playlist_uri, track_uri):
            return

        uri = f"{track_uri}?context={playlist_uri}" if track_uri else playlist_uri

        # Fallback path: Windows ShellExecute if Spotify/Spicetify isn't connected
        prev_hwnd = user32.GetForegroundWindow()
        user32.keybd_event(VK_MEDIA_STOP, 0, 0, 0)
        time.sleep(0.03)
        user32.keybd_event(VK_MEDIA_STOP, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.12)

        if _LAUNCH_SEQ != my_seq:
            return

        spotify_pids = _get_spotify_pids()
        user32.LockSetForegroundWindow(LSFW_LOCK)
        _open_uri_hidden(uri)

        hide_thread = threading.Thread(
            target=_hide_new_spotify_windows,
            args=(spotify_pids, 1.2, my_seq),
            daemon=True,
        )
        hide_thread.start()

        if restore_focus and prev_hwnd:
            time.sleep(0.1)
            if _LAUNCH_SEQ == my_seq:
                try:
                    user32.SetForegroundWindow(prev_hwnd)
                except Exception:
                    pass

        hide_thread.join()
        if _LAUNCH_SEQ == my_seq:
            user32.LockSetForegroundWindow(LSFW_UNLOCK)

    threading.Thread(target=_run, daemon=True).start()
