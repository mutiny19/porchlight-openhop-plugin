# SPDX-License-Identifier: GPL-3.0-only
"""0.15.2 (0.14.4 on the earlier page): two more ways a post could go out unscoped, found in the catalogue review of 0.14.3.

1. The Save button stripped a lone '#' before it checked anything, so the check never saw it.
2. An answer from the Repeater before, arriving late, became the new Repeater's version.
"""
import hashlib
import json
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

import porchlight.porch as pc
from test_0130 import Recorder

ROOT = Path(__file__).resolve().parents[1]
IN_KEY = hashlib.sha256(b"#in").digest()[:16].hex()
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")

# ---- 1. through the buttons ------------------------------------------------------------------------------------
# The page's own code from the form to the Light/Turn off/Remove handler, run in node with the page's fields, its
# settings store and openHop's /api/stats stood in for. Every write to the settings is recorded.
BUTTONS = r"""
const els = {};
const option = (v) => ({ value: String(v) });
const field = (id, opts) => (els[id] = { id, value: "", checked: false, placeholder: "", textContent: "",
  options: (opts || []).map(option), append(o) { this.options.push(o); } });
global.Option = function (text, value) { return { text, value: String(value) }; };
field("p-area"); field("p-top-count");
field("p-top-hours", [24, 48, 72, 168]); field("p-max-hops", [0, 2, 4, 6, 8]); field("p-max-parts", [1, 2, 3, 4]);
field("p-ann-hour", [1, 2, 3, 4]); field("p-ann-day", [1, 2, 3, 4, 6, 8, 12]); field("p-announce"); field("p-scope");
field("p-bots"); field("p-bot-traffic", ["exclude", "include"]);
const $ = (id) => els[id];
const run = JSON.parse(process.argv[process.argv.length - 1]);
let store = run.stored; const writes = [];
const readSettings = async () => JSON.parse(JSON.stringify(store));
const saveSettings = async (next) => { writes.push(JSON.parse(JSON.stringify(next))); store = next; return next; };
const api = async (path) => (path === "/api/stats" ? { version: run.version } : {});
const data = { porch: {} }; let repeaterVersion = null, cfg = null, cfgAt = 0;
const connect = async (c) => c, finishRemove = async () => {}, toMap = () => {};
FORM
ASK
(async () => {
  fillPorchFields(store);                                   // the porch sheet opens showing what is saved
  const form = Object.fromEntries(Object.entries(els).filter(([k]) => k.startsWith("p-")).map(([k, e]) => [k, k === "p-announce" ? e.checked : e.value]));
  form["p-scope"] = run.typed;                              // what the sheet hands over for Region scope
  let note = "";
  try {
    if (run.button === "save") { await savePorch(form); note = "Saved"; }
    else if (run.button === "scope-fix") { await clearScope(); note = "cleared: posts go to every repeater"; }
    else await porchRequest(run.button, form);
  } catch (e) { note = (run.button === "save" ? "Not saved: " : "Didn't work: ") + e.message; }
  console.log(JSON.stringify({ writes, stored: store.region_scope, note, status: note }));
})();
"""


def press(button, typed, version="1.1.5", stored="east"):
    page = (ROOT / "plugin" / "ui" / "index.html").read_text()
    form = page[page.index("// <porch-form>"):page.index("// </porch-form>")]
    ask = page[page.index("// <porch-ask>"):page.index("// </porch-ask>")]
    run = {"button": button, "typed": typed, "version": version,
           "stored": {"region_scope": stored, "api_token": "t", "area": "Springfield, IL"}}
    out = subprocess.run(["node", "-e", BUTTONS.replace("FORM", form).replace("ASK", ask), "--", json.dumps(run)],
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout)


def ASK_FORM(area):
    """The same script with `area` typed into Area name (tests/test_0153.py)."""
    page = (ROOT / "plugin" / "ui" / "index.html").read_text()
    form = page[page.index("// <porch-form>"):page.index("// </porch-form>")]
    ask = page[page.index("// <porch-ask>"):page.index("// </porch-ask>")]
    return BUTTONS.replace("FORM", form).replace("ASK", ask).replace(
        'let note = "";', 'form["p-area"] = ' + json.dumps(area) + '; let note = "";', 1)


@node
@pytest.mark.parametrize("typed", ["#", " # ", "#  ", "east!", "##in", "$private"])
def test_save_refuses_what_is_not_a_region_and_writes_nothing(typed):
    r = press("save", typed)
    assert r["writes"] == [] and r["stored"] == "east"          # no settings write: east remains in effect
    assert r["note"].startswith("Not saved: ") and ("isn't a region name" in r["note"] or "private region" in r["note"])


@node
@pytest.mark.parametrize("typed,saved", [("", ""), ("   ", ""), ("#east", "east"), ("north", "north"), (" #in ", "in")])
def test_save_still_takes_a_blank_field_and_a_region(typed, saved):
    r = press("save", typed)
    assert len(r["writes"]) == 1 and r["stored"] == saved and r["note"].startswith("Saved")


@node
def test_save_refuses_any_region_on_a_repeater_too_old_for_it():
    r = press("save", "north", version="1.1.4")
    assert r["writes"] == [] and r["stored"] == "east" and "needs openHop Repeater 1.1.5" in r["note"]


@node
@pytest.mark.parametrize("typed", ["#", "east!"])
def test_light_the_porch_checks_the_form_too(typed):
    r = press("light", typed)
    assert r["writes"] == [] and r["stored"] == "east" and r["note"].startswith("Didn't work: ")


@node
@pytest.mark.parametrize("button", ["off", "remove"])
@pytest.mark.parametrize("typed", ["#", "east!"])
def test_turn_off_and_remove_always_work_and_leave_the_saved_region(button, typed):
    r = press(button, typed)
    assert len(r["writes"]) == 1 and r["writes"][0]["light_request"]["action"] == button
    assert r["stored"] == "east"                                  # not cleared, and not replaced by what was typed


@node
def test_the_form_keeps_a_lone_hash_so_the_check_sees_it():
    page = (ROOT / "plugin" / "ui" / "index.html").read_text()
    block = page[page.index("// <porch-form>"):page.index("// </porch-form>")]
    cases = ["#", " # ", "#in", "##in", "", "  ", "in"]
    out = subprocess.run(["node", "-e", "const $ = () => ({});\n" + block + f"\nconsole.log(JSON.stringify({json.dumps(cases)}.map(scopeTyped)));"],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["#", "#", "in", "##in", "", "", "in"]


@node
def test_the_one_press_way_out_clears_only_the_region():
    """A lit porch that sends nothing shows why on the main page, with one button beside it."""
    r = press("scope-fix", "whatever is typed in the porch window is not used", version="1.1.4")
    assert len(r["writes"]) == 1 and r["stored"] == ""
    assert r["writes"][0]["area"] == "Springfield, IL" and r["writes"][0]["api_token"] == "t"     # nothing else changes
    assert "light_request" not in r["writes"][0] and "every repeater" in r["status"]
    page = (ROOT / "plugin" / "ui" / "index.html").read_text()
    assert 'fix: ["Clear the region: post to every repeater", () => rpc("clearScope")' in page
    assert 'if (m.what === "clearScope") return clearScope();' in page and "Lit, but sending nothing: ${p.scope_problem}" in page


# ---- 2. a late answer from the Repeater before -----------------------------------------------------------------
class Endpoint(Recorder):
    """An openHop Repeater at an address. hold: its /api/stats answer waits until released."""

    def __init__(self, base, version, token="t", hold=False):
        super().__init__(version)
        self.base, self.token = base, token
        self.asked, self.release = threading.Event(), threading.Event()
        if not hold:
            self.release.set()

    def call(self, method, path, body=None, **q):
        if path == "/api/stats":
            self.asked.set()
            assert self.release.wait(10), "the held answer was never released"
        return super().call(method, path, body, **q)


def porch(tmp_path, api, **cfg):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 30, **cfg}, api)
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a, **k: None
    p.check = lambda: True
    return p


def test_a_late_answer_from_the_old_repeater_changes_nothing_and_its_reply_is_not_sent(tmp_path):
    """The review's sequence: hold back 1.1.5's /api/stats while a reply is being prepared, switch to 1.1.4,
    see it blocked, then release the old answer."""
    cfg = {"max_posts_per_hour": 30, "region_scope": "in"}
    new = Endpoint("http://repeater-a:8000", "1.1.5", hold=True)
    p = porch(tmp_path, new, region_scope="in")
    pending = {}
    t = threading.Thread(target=lambda: pending.update(sent=p.say("a reply in preparation")))
    t.start()
    assert new.asked.wait(10)                                    # the reply is waiting for 1.1.5's version

    old = Endpoint("http://repeater-b:8000", "1.1.4")
    p.configure(cfg, old)                                        # the owner switches to a 1.1.4 Repeater
    assert p.say("two") is False and old.bodies == []            # read fresh, and blocked
    assert p.view()["repeater_version"] == "1.1.4"

    new.release.set()                                            # now the old answer arrives
    t.join(10)
    assert not t.is_alive()
    assert pending["sent"] is False                              # the pending reply does not go through
    assert new.bodies == [] and old.bodies == []                 # to either Repeater, scoped or unscoped
    v = p.view()
    assert v["repeater_version"] == "1.1.4" and "needs openHop Repeater 1.1.5" in v["scope_problem"]
    assert p.say("three") is False and old.bodies == []          # and it stays blocked


def test_a_late_answer_does_not_block_a_repeater_that_can_send_scoped_posts(tmp_path):
    """The other way round: the late answer is from a 1.1.4, the Repeater now in use is a 1.1.5."""
    cfg = {"max_posts_per_hour": 30, "region_scope": "in"}
    before = Endpoint("http://repeater-b:8000", "1.1.4", hold=True)
    p = porch(tmp_path, before, region_scope="in")
    pending = {}
    t = threading.Thread(target=lambda: pending.update(sent=p.say("a reply in preparation")))
    t.start()
    assert before.asked.wait(10)
    now = Endpoint("http://repeater-a:8000", "1.1.5")
    p.configure(cfg, now)
    assert p.say("two") and now.bodies[-1]["flood_scope_key"] == IN_KEY
    before.release.set()
    t.join(10)
    assert pending["sent"] is False and before.bodies == []      # the reply prepared for the old one is dropped
    assert p.say("three") and now.bodies[-1]["flood_scope_key"] == IN_KEY and p.view()["scope_problem"] is None


def test_nothing_remembered_lets_a_scoped_post_out(tmp_path):
    """Whatever was read before, each post asks the Repeater that will send it, at that moment."""
    a = Endpoint("http://repeater-a:8000", "1.1.5")
    p = porch(tmp_path, a, region_scope="in")
    assert p.say("one") and p._rv[2] == pc.endpoint(a) == ("http://repeater-a:8000", "t")
    assert pc.endpoint(None) is None
    a.version = "1.1.4"                          # the same address and token, but now an older Repeater answers
    assert p._rv[0] == "1.1.5"                   # what the porch last read still says 1.1.5
    assert p.say("two") is False and len(a.bodies) == 1
    assert "needs openHop Repeater 1.1.5" in p.view()["scope_problem"]
    a.version = "1.1.5"                          # updated again: posts resume by themselves
    assert p.say("three") and a.bodies[-1]["flood_scope_key"] == IN_KEY


def test_a_version_that_cannot_be_read_at_the_moment_of_sending_sends_nothing(tmp_path):
    a = Endpoint("http://repeater-a:8000", "1.1.5")
    p = porch(tmp_path, a, region_scope="in")
    assert p.say("one")
    a.version = Exception                        # /api/stats fails (openHop restarting)
    assert p.say("two") is False and len(a.bodies) == 1          # not sent on the version read a moment ago
    assert "this one is unknown" in p.view()["scope_problem"]    # and the porch page says so
    a.version = "1.1.5"
    assert p.say("three") and a.bodies[-1]["flood_scope_key"] == IN_KEY


def test_a_porch_with_no_region_never_asks_and_is_never_held_up(tmp_path):
    a = Endpoint("http://repeater-a:8000", Exception)             # even with /api/stats failing
    p = porch(tmp_path, a)
    assert p.say("one") and "flood_scope_key" not in a.bodies[0] and a.stats_reads == 0
