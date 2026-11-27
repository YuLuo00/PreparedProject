"""Read/inspect only agent-created background travel targets via local CDP."""
import json
import sys
import requests
import websocket
import base64
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://127.0.0.1:9222"
seq = 0

def call(ws, method, params=None):
    global seq
    seq += 1
    ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
    while True:
        reply = json.loads(ws.recv())
        if reply.get("id") == seq:
            if "error" in reply:
                raise RuntimeError(reply["error"])
            return reply.get("result", {})

mode = sys.argv[1]
if mode in ("new", "close"):
    ws = websocket.create_connection(requests.get(BASE + "/json/version", timeout=5).json()["webSocketDebuggerUrl"], suppress_origin=True, timeout=30)
    try:
        if mode == "new":
            print(json.dumps(call(ws, "Target.createTarget", {"url": "about:blank", "background": True})))
        else:
            print(json.dumps(call(ws, "Target.closeTarget", {"targetId": sys.argv[2]})))
    finally:
        ws.close()
else:
    target = next(t for t in requests.get(BASE + "/json/list", timeout=5).json() if t["id"] == sys.argv[2])
    ws = websocket.create_connection(target["webSocketDebuggerUrl"], suppress_origin=True, timeout=40)
    try:
        if mode == "nav":
            print(json.dumps(call(ws, "Page.navigate", {"url": sys.argv[3]})))
        elif mode == "eval":
            expression = sys.stdin.read()
            result = call(ws, "Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
            if "exceptionDetails" in result:
                raise RuntimeError(result["exceptionDetails"])
            print(json.dumps(result.get("result", {}).get("value"), ensure_ascii=False))
        elif mode == "shot":
            data = call(ws, "Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]
            Path(sys.argv[3]).write_bytes(base64.b64decode(data))
            print("Saved screenshot")
        elif mode == "hover-refund":
            result = call(ws, "Runtime.evaluate", {"expression": "(()=>{let item=[...document.querySelectorAll('.data-detail-item')].find(e=>getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().width);let e=item.querySelector('.refundAndChangeRule .apep-hover-trigger');e.scrollIntoView({block:'center'});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()", "returnByValue": True})
            if "exceptionDetails" in result:
                raise RuntimeError(result["exceptionDetails"])
            point = result["result"]["value"]
            print(json.dumps(call(ws, "Input.dispatchMouseEvent", {"type": "mouseMoved", **point})))
    finally:
        ws.close()
