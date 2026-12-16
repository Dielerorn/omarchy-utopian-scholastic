#!/usr/bin/env python3
"""
Streams live Hyprland visible-window geometry (mapped non-fullscreen windows
across every monitor's active workspace) + current Omarchy theme slug as
compact newline-delimited JSON for utopian-scholastic.chrome.
Blocks on Hyprland's native socket2 with minimal CPU usage.
"""

import json
import os
import socket
import subprocess
import sys
import time


def run_json(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=1.5)
        return json.loads(out.decode("utf-8", errors="replace"))
    except Exception:
        return None


def read_theme_slug():
    state_dir = os.path.expanduser("~/.local/state/omarchy/current")
    try:
        with open(os.path.join(state_dir, "theme.name"), "r", encoding="utf-8") as f:
            raw = f.read().strip().lower()
            return raw.replace(" ", "-")
    except Exception:
        return ""


def build_snapshot():
    theme = read_theme_slug()
    if theme not in ("utopian-scholastic", "utopian-scholastic-dark"):
        return {"theme": theme, "windows": [], "fullscreenMonitors": []}

    monitors = run_json(["hyprctl", "monitors", "-j"]) or []
    clients = run_json(["hyprctl", "clients", "-j"]) or []
    active = run_json(["hyprctl", "activewindow", "-j"]) or {}
    active_addr = active.get("address", "")

    mon_by_id = {}
    active_ws_by_mon = {}
    mon_has_fs = set()
    mon_true_fs_names = set()
    for m in monitors:
        mid = m.get("id")
        ws_id = (m.get("activeWorkspace") or {}).get("id")
        spec_ws_id = (m.get("specialWorkspace") or {}).get("id", 0)
        mon_by_id[mid] = {
            "name": m.get("name", ""),
            "x": m.get("x", 0),
            "y": m.get("y", 0),
            "width": m.get("width", 0),
            "height": m.get("height", 0),
            "scale": m.get("scale", 1.0) or 1.0,
        }
        active_ws_by_mon[mid] = {ws_id} | ({spec_ws_id} if spec_ws_id else set())

    for c in clients:
        if not c.get("mapped") or c.get("hidden"):
            continue
        mid = c.get("monitor")
        ws_id = (c.get("workspace") or {}).get("id")
        if ws_id in active_ws_by_mon.get(mid, set()):
            fs = c.get("fullscreen", 0)
            fs_client = c.get("fullscreenClient", 0)
            if bool(fs) or bool(fs_client):
                mon_has_fs.add(mid)
                if fs == 2 or fs_client == 2:
                    m = mon_by_id.get(mid)
                    if m:
                        mon_true_fs_names.add(m["name"])
                continue
            m = mon_by_id.get(mid)
            if m:
                size = c.get("size", [0, 0])
                at = c.get("at", [0, 0])
                scale = m["scale"]
                lw = size[0] / scale
                lh = size[1] / scale
                mw = m["width"] / scale
                mh = m["height"] / scale
                lx = (at[0] - m["x"]) / scale
                ly = (at[1] - m["y"]) / scale
                if lw >= mw - 6 and lh >= mh - 36 and lx <= 4 and ly <= 36:
                    mon_has_fs.add(mid)
                    if ly <= 4 and lh >= mh - 8:
                        mon_true_fs_names.add(m["name"])

    windows = []
    for c in clients:
        if not c.get("mapped") or c.get("hidden"):
            continue
        mid = c.get("monitor")
        if mid in mon_has_fs:
            continue
        ws_id = (c.get("workspace") or {}).get("id")
        if ws_id not in active_ws_by_mon.get(mid, set()):
            continue
        m = mon_by_id.get(mid)
        if not m:
            continue
        size = c.get("size", [0, 0])
        at = c.get("at", [0, 0])
        if len(size) != 2 or size[0] < 140 or size[1] < 110:
            continue
        scale = m["scale"]
        lx = (at[0] - m["x"]) / scale
        ly = (at[1] - m["y"]) / scale
        lw = size[0] / scale
        lh = size[1] / scale
        mw = m["width"] / scale
        mh = m["height"] / scale
        if lx + lw < 20 or ly + lh < 20 or lx > mw - 20 or ly > mh - 20 or ly < -20:
            continue
        addr = c.get("address", "")
        windows.append({
            "addr": addr,
            "monitor": m["name"],
            "x": round(lx, 1),
            "y": round(ly, 1),
            "w": round(lw, 1),
            "h": round(lh, 1),
            "focused": addr == active_addr and bool(addr),
        })

    windows.sort(key=lambda w: (1 if w["focused"] else 0, w["addr"]))

    return {
        "theme": theme,
        "windows": windows,
        "fullscreenMonitors": sorted(mon_true_fs_names),
    }


def emit(last_serialized):
    snap = build_snapshot()
    line = json.dumps(snap, separators=(",", ":"))
    if line != last_serialized:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
    return line


def main():
    last = emit("")
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    xdg = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
    sock_path = os.path.join(xdg, "hypr", sig, ".socket2.sock")

    interesting = (
        "activewindow>>",
        "activewindowv2>>",
        "workspace>>",
        "workspacev2>>",
        "focusedmon>>",
        "focusedmonv2>>",
        "fullscreen>>",
        "movewindow>>",
        "movewindowv2>>",
        "openwindow>>",
        "closewindow>>",
        "changefloatingmode>>",
        "activespecial>>",
        "configreloaded>>",
    )

    while True:
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.settimeout(1.5)
            s.connect(sock_path)
            buf = ""
            while True:
                try:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    buf += chunk.decode("utf-8", errors="replace")
                    dirty = False
                    while "\n" in buf:
                        ev, buf = buf.split("\n", 1)
                        if ev.startswith(interesting):
                            dirty = True
                    if dirty:
                        last = emit(last)
                except socket.timeout:
                    last = emit(last)
            s.close()
        except Exception:
            time.sleep(1.5)
            last = emit(last)


if __name__ == "__main__":
    main()
