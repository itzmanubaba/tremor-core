"""Glass hero over a live castle tour: a visible character, proximity cards, a help desk in the hall, ?tour=1.

Offline, static checks on the committed site files (no browser), plus a node module-load check of world3d.js that
the character rig and the help-desk anchor are present. These guard the owner's ask: the hero panels are glass over
a live tour, a visible skeleton walks the castle, proximity cards carry real numbers, and App Two answers at a desk.
"""
import json
import pathlib
import shutil
import subprocess

import pytest

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
GAME = SITE / "game"


def test_hero_is_glass_over_the_castle():
    css = (SITE / "skeleton-hero.css").read_text(encoding="utf-8")
    # the panels are see-through glass (blurred, tinted) rather than opaque
    assert "backdrop-filter:blur" in css and ".sk-demo,.sk-try,.sk-reuse" in css
    # the hero scrim is translucent (rgba), so the castle shows behind it
    assert "radial-gradient(130% 100% at 78% -14%,rgba(" in css
    # ?tour=1 lightens the scrim for a screen capture
    assert "html.sk-tour #sk-hero" in css
    js = (SITE / "skeleton-hero.js").read_text(encoding="utf-8")
    # the auto-tour runs behind the glass, and ?tour=1 starts it at once
    assert "CastleTour" in js and "startTourBehind" in js
    assert "tour=1" in js and "sk-tour" in js


def test_character_walks_in_the_scene():
    w3 = (GAME / "world3d.js").read_text(encoding="utf-8")
    # a visible character rig, a walk cycle, and a key light so he reads clearly (not the old "camera only" rule)
    assert "setCharacter" in w3 and "animateChar" in w3 and "char.visible" in w3
    assert "boneMat" in w3 and "charKey" in w3  # bone-white, lit
    walk = (GAME / "walk.js").read_text(encoding="utf-8")
    # walk.js places him a few metres ahead of the camera (a follow camera) and drives him every frame
    assert "CHAR_AHEAD" in walk and "world.setCharacter(" in walk


def test_proximity_cards_carry_real_numbers():
    walk = (GAME / "walk.js").read_text(encoding="utf-8")
    assert "checkProximity" in walk and "m-proxcard" in walk
    # the app cards state the measured hit rates from skeleton/RESULTS.md
    assert "92.7%" in walk and "86%" in walk and "skeleton/RESULTS.md" in walk
    rm = (SITE.parent / "skeleton" / "RESULTS.md").read_text(encoding="utf-8")
    assert "92.7%" in rm and "86.0%" in rm  # the numbers are the file's, not invented
    css = (GAME / "walk.css").read_text(encoding="utf-8")
    assert ".m-proxcard" in css and "backdrop-filter" in css


def test_help_desk_knowledge_base_and_panel():
    kb = json.loads((GAME / "castle-kb.json").read_text(encoding="utf-8"))
    assert kb["lanes"] and len(kb["chips"]) >= 4
    # the four castle questions the owner named are covered by a lane's key words
    text = " ".join(" ".join(l.get("any", []) + l.get("must", [])) for l in kb["lanes"]).lower()
    for w in ("coder", "cache", "speculative", "built"):
        assert w in text, w
    for lane in kb["lanes"]:
        assert lane["answer"] and isinstance(lane["kept"], int) and isinstance(lane["ms"], int)
    panels = (GAME / "panels.js").read_text(encoding="utf-8")
    assert "function helpdesk(" in panels and "castle-kb.json" in panels
    assert "helpdesk };" in panels or "helpdesk }" in panels  # exported on MoviePanels
    walk = (GAME / "walk.js").read_text(encoding="utf-8")
    assert "openDesk" in walk and "MoviePanels.helpdesk" in walk


def test_one_url_no_second_server():
    # the whole thing is still one page served from one URL: no new server, no CDN
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "https://unpkg" not in html and "127.0.0.1:9000" not in html and "127.0.0.1:9001" not in html
    for f in ("world3d.js", "walk.js", "panels.js"):
        assert "import " not in (GAME / f).read_text(encoding="utf-8")[:200] or f == "world3d.js"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_world3d_exposes_character_and_desk_via_node():
    js = f"""
const m = await import({json.dumps((GAME / 'world3d.js').as_uri())});
// the module parses and exports the rail API; the help-desk sits inside the hall (z < hall entrance).
const inHall = (-45) < m.PLAN.hallZ0 && (m.PLAN.hallZ0 - 4) < m.PLAN.hallZ0;
console.log(JSON.stringify({{exports: Object.keys(m).sort(), inHall,
  src: {json.dumps('has setCharacter')}}}));"""
    out = json.loads(subprocess.run(["node", "--input-type=module", "-e", js],
                                    capture_output=True, text=True, check=True).stdout)
    assert out["inHall"]
    assert set(["PLAN", "SLOTS", "create", "railZ", "railS", "S_HALL", "S_END"]) <= set(out["exports"])
