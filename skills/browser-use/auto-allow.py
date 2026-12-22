#!/usr/bin/env python3
"""Watch Chrome for the 'Allow remote debugging?' sheet and press its Allow button through Accessibility.

The press targets the button itself, so it works while Chrome is behind another window.
"""
import json, subprocess, sys, time
QUERY = json.dumps({"command_id":"sheet","command":"collectAll","application":"Google Chrome","max_depth":10,
  "attributes_to_return":["AXRole","AXTitle","AXPosition","AXSize","AXEnabled"]})
def val(a,k):
    y=a.get(k); return y.get("any_value") if isinstance(y,dict) else y
def parse_pt(s):
    if not s: return None
    try:
        x,y = s.strip("()").split(","); return float(x), float(y)
    except Exception: return None
def scan():
    out = subprocess.run(["axorc","raw","--stdin","--scan-all","--no-stop-first","--timeout","40"],input=QUERY,capture_output=True,text=True).stdout
    try: d=json.loads(out)
    except Exception: return None
    items=d
    for k in ("data","elements","results","matches"):
        if isinstance(items,dict) and k in items: items=items[k]
    if isinstance(items,dict):
        for k in ("elements","results","matches","data"):
            if k in items: items=items[k]; break
    if not isinstance(items,list): return None
    for it in items:
        a=it.get("attributes") or it
        role=val(a,"AXRole"); title=val(a,"AXTitle") or ""
        pos=parse_pt(val(a,"AXPosition")); size=parse_pt(val(a,"AXSize"))
        if role=="AXSheet" and "Allow remote debugging" in title and pos and size: return pos,size
def peekaboo(*args):
    out = subprocess.run(["peekaboo",*args,"--json"],capture_output=True,text=True).stdout
    try: return json.loads(out)
    except ValueError: return {}
def sheet_window(sheet):
    (sx,sy),(sw,sh)=sheet
    for w in (peekaboo("window","list","--app","Google Chrome").get("data") or {}).get("windows") or []:
        b=w.get("bounds") or {}
        if all(abs(b.get(k,-9999)-v)<=2 for k,v in (("x",sx),("y",sy),("width",sw),("height",sh))):
            return w.get("window_id") or w.get("windowID") or w.get("id")
def press_allow(sheet, dry):
    """True once the sheet closed after a press; never falls back to a click at screen coordinates."""
    window=sheet_window(sheet)
    if window is None: print("sheet window not found", flush=True); return False
    data=peekaboo("see","--window-id",str(window),"--tree","--no-screenshot").get("data") or {}
    snapshot=data.get("snapshot_id") or data.get("snapshotId")
    allow=[e for e in data.get("ui_elements") or data.get("elements") or [] if (e.get("label") or e.get("title"))=="Allow" and e.get("role")=="button"]
    if not snapshot or len(allow)!=1: print("Allow button not found", flush=True); return False
    if dry: print("DRY: would press", allow[0]["id"], flush=True); return False
    # Peekaboo reports a changed target when the sheet closes, so the sheet itself is the evidence.
    peekaboo("click","--on",allow[0]["id"],"--snapshot",snapshot)
    time.sleep(1)
    closed=sheet_window(sheet) is None
    print("CLICKED Allow" if closed else "Allow pressed but the sheet is still open", flush=True)
    return closed
if "--help" in sys.argv:
    print("usage: auto-allow.py [--once] [--dry]")
    sys.exit(0)

once = "--once" in sys.argv
dry = "--dry" in sys.argv
while True:
    sheet = scan()
    if sheet:
        print(time.strftime("%H:%M:%S"), "sheet at", sheet, flush=True)
        pressed = press_allow(sheet, dry)
        if once: sys.exit(0 if pressed or dry else 1)
    elif once:
        print("no sheet", flush=True); break
    time.sleep(2)
