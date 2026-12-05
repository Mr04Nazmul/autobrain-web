#!/usr/bin/env python3
"""
AutoBrain Website Panel — a real browser inside AutoBrain.

Separate from the restricted demo recorder in app.py (that one stays
network-blocked on purpose). This panel is the operator's OWN browser:

  - Address bar: type a URL (facebook.com) or words ("best airdrop 2026")
    and it opens the site or searches Google — see browser_core.py.
  - PERSISTENT profile: the Chromium profile lives in
    data/browser_profile/, so logins survive restarts. The operator signs
    in ONCE (e.g. the airdrop Gmail on Google / a site's "Continue with
    Google") by clicking and typing in the panel itself, and stays
    signed in afterwards.
  - Interaction: the page is streamed as screenshots; clicks, typing,
    Enter/Tab, scroll, back/forward/reload are sent from the panel UI.
  - Single operator, loopback only — same trust model as app.py.
    Do NOT expose this publicly: whoever can open the panel controls a
    signed-in browser.

Honest limit: Google sometimes refuses sign-in from automated/headless
browsers ("this browser or app may not be secure"). If that happens, run
with AUTOBRAIN_HEADED=1 on a machine with a display and sign in there —
the same profile folder keeps the session for later headless runs.

Run (alongside or instead of app.py):
  pip install -r requirements.txt
  python -m playwright install chromium
  python browser_panel.py            # http://127.0.0.1:8001
Env:
  AUTOBRAIN_PROFILE  profile dir (default data/browser_profile)
  AUTOBRAIN_CHROMIUM chromium executable path override
  AUTOBRAIN_HEADED   "1" = visible browser window
"""

import asyncio
import base64
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from playwright.async_api import async_playwright

from browser_core import resolve_target

ROOT = Path(__file__).resolve().parent
PROFILE = os.environ.get("AUTOBRAIN_PROFILE", str(ROOT / "data" / "browser_profile"))
VIEWPORT = {"width": 900, "height": 560}

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>AutoBrain Browser</title>
<style>body{font-family:system-ui;background:#eef3f9;margin:0;color:#172339}
header{background:#fff;padding:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
input{flex:1;min-width:160px;padding:10px;border:1px solid #ccd5e1;border-radius:8px}
button{padding:10px 12px;border:1px solid #ccd5e1;border-radius:8px;background:#4b52d7;color:#fff}
button.nav{background:#fff;color:#172339}
#screen{width:100%;display:block;background:#fff}
#bar{padding:8px 10px;background:#fff;display:flex;gap:6px}
#typebox{flex:1}
#status{padding:6px 10px;color:#197251;font-size:14px}</style>
<header>
<button class=nav id=back title="Back">&#8592;</button>
<button class=nav id=fwd title="Forward">&#8594;</button>
<button class=nav id=reload title="Reload">&#8635;</button>
<input id=addr placeholder="Website kholo ba search koro — jemon facebook.com ba best airdrop 2026">
<button id=go>Go / Search</button>
</header>
<div id=status>Ready — ekbar Gmail login kore rakhle login theke jabe</div>
<img id=screen alt="browser">
<div id=bar><input id=typebox placeholder="Ekhane likhe Send chaple page e type hobe"><button id=send>Send text</button><button class=nav id=enter>Enter</button></div>
<script>
const ws=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws');
const img=document.getElementById('screen'),addr=document.getElementById('addr'),status=document.getElementById('status');
const send=o=>ws.readyState===1&&ws.send(JSON.stringify(o));
ws.onmessage=e=>{const m=JSON.parse(e.data);
 if(m.type==='frame'){img.src='data:image/jpeg;base64,'+m.image; if(m.url&&document.activeElement!==addr)addr.value=m.url;}
 if(m.type==='status')status.textContent=m.text;};
document.getElementById('go').onclick=()=>send({action:'goto',text:addr.value});
addr.onkeydown=e=>{if(e.key==='Enter')send({action:'goto',text:addr.value});};
document.getElementById('back').onclick=()=>send({action:'back'});
document.getElementById('fwd').onclick=()=>send({action:'forward'});
document.getElementById('reload').onclick=()=>send({action:'reload'});
document.getElementById('send').onclick=()=>{const t=document.getElementById('typebox');send({action:'type',text:t.value});t.value='';};
document.getElementById('enter').onclick=()=>send({action:'key',key:'Enter'});
img.onclick=e=>{const r=img.getBoundingClientRect();
 send({action:'click',x:(e.clientX-r.left)/r.width*900,y:(e.clientY-r.top)/r.height*560});};
img.onwheel=e=>{e.preventDefault();send({action:'scroll',dy:e.deltaY});},{passive:false};
</script>"""


@asynccontextmanager
async def lifespan(app):
    Path(PROFILE).mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            PROFILE,
            executable_path=os.environ.get("AUTOBRAIN_CHROMIUM") or None,
            headless=os.environ.get("AUTOBRAIN_HEADED") != "1",
            viewport=VIEWPORT,
        )
        app.state.context = context
        app.state.page = context.pages[0] if context.pages else await context.new_page()
        yield
        await context.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
def home():
    return HTMLResponse(PAGE)


@app.websocket("/ws")
async def session(ws: WebSocket):
    if ws.headers.get("origin", "") not in {
        "http://" + ws.headers.get("host", ""),
        "https://" + ws.headers.get("host", ""),
    }:
        await ws.close(code=1008)
        return
    await ws.accept()
    page = app.state.page
    lock = asyncio.Lock()

    async def frame():
        async with lock:
            try:
                shot = await page.screenshot(type="jpeg", quality=70)
                await ws.send_json(
                    {"type": "frame", "image": base64.b64encode(shot).decode(), "url": page.url}
                )
            except Exception:
                pass

    async def status(text):
        await ws.send_json({"type": "status", "text": text})

    await frame()
    try:
        while True:
            msg = await ws.receive_json()
            action = msg.get("action")
            try:
                if action == "goto":
                    url = resolve_target(str(msg.get("text", "")))
                    await status("Khulchi: " + url)
                    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                elif action == "click":
                    await page.mouse.click(float(msg.get("x", 0)), float(msg.get("y", 0)))
                    await page.wait_for_timeout(400)
                elif action == "type":
                    await page.keyboard.type(str(msg.get("text", "")), delay=30)
                elif action == "key":
                    await page.keyboard.press(str(msg.get("key", "Enter")))
                elif action == "scroll":
                    await page.mouse.wheel(0, float(msg.get("dy", 300)))
                elif action == "back":
                    await page.go_back(timeout=15000)
                elif action == "forward":
                    await page.go_forward(timeout=15000)
                elif action == "reload":
                    await page.reload(timeout=30000)
                else:
                    continue
            except Exception:
                await status("Holo na — page ta aste pare nai ba action ta mile nai")
            await frame()
    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
