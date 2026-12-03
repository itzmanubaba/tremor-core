"""Capture desktop + phone screenshots of the two new walk-in app rooms and the hall architecture board.

Drives the walk-in castle (site/index.html, the game in #world) through its own API (window.MovieGame), so it does
not depend on WebGL rendering a frame: it dismisses the hero, enters the Great Hall (shows the "one core -> many
apps" board), then opens each app room panel and types a reworded question to fire a cache-hit callout.
  .venv/bin/python scripts/capture_castle_apps.py [base_url]
Writes PNGs into site/docs/img/.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cdp import Page

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "docs" / "img"
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
VIEWS = [("desktop", 1280, 800, False), ("phone", 390, 844, True)]


async def save(p, name):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes(await p.shot(fmt="png"))
    print("wrote", name)


async def enter_hall(p):
    # dismiss the Skeleton Crew hero, then jump the walk straight into the Great Hall through the game API.
    await p.js("var h=document.getElementById('sk-enter'); if(h) h.click();")
    await asyncio.sleep(1.2)
    await p.js("(function(){var G=window.MovieGame; if(G){G.jump(G.segs.length-1,true); G.enterHall();}})()")
    await asyncio.sleep(1.5)


async def open_room(p, rid):
    await p.js(f"(function(){{var G=window.MovieGame; if(!G) return; var d=G.doors.find(x=>x.id==='{rid}'); if(d) G.openRoom(d);}})()")
    # openRoom turns to face the door and waits ~1 s before the panel opens
    for _ in range(40):
        await asyncio.sleep(0.15)
        if await p.js("!!(window.MovieGame && window.MovieGame.state && window.MovieGame.state.panel)"):
            break
    await asyncio.sleep(0.8)


async def drive_demo(p, text):
    # type a reworded question into the room's self-serve box and submit, to show a cache-hit callout
    ok = await p.js("(function(){var i=document.querySelector('.m-tryinput'); return !!i;})()")
    if not ok:
        return
    await p.js("document.querySelector('.m-tryinput').focus()")
    await p.insert(text)
    await asyncio.sleep(0.3)
    await p.js("document.querySelector('.m-tryform').requestSubmit()")
    await asyncio.sleep(0.8)


async def run_view(name, w, h, mobile):
    # swiftshader gives the headless shell a WebGL context so the 3D walk-in actually starts
    port = 9340 + (1 if mobile else 0)
    p = await Page.open(BASE + "/", w, h, port=port, extra=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
    await p.send("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=2, mobile=mobile)
    await asyncio.sleep(3)
    # wait for the game to come up (window.MovieGame); if WebGL never starts we fall through to the static page
    for _ in range(40):
        if await p.js("!!window.MovieGame"):
            break
        await asyncio.sleep(0.25)
    print(name, "MovieGame:", await p.js("!!window.MovieGame"))
    await enter_hall(p)
    await save(p, f"castle_arch_{name}.png")           # the hall with the one-core-many-apps board
    await open_room(p, "classroom")
    await drive_demo(p, "can you write a palindrome checker for me?")
    await save(p, f"room_classroom_{name}.png")
    await p.key("Escape"); await p.key("Escape", False); await asyncio.sleep(0.8)
    await open_room(p, "helpdesk")
    await drive_demo(p, "how do I get my money back?")
    await save(p, f"room_helpdesk_{name}.png")
    await p.close()


async def main():
    for name, w, h, mobile in VIEWS:
        try:
            await run_view(name, w, h, mobile)
        except Exception as e:  # noqa: BLE001
            print(f"{name} capture failed:", type(e).__name__, e)


if __name__ == "__main__":
    asyncio.run(main())
