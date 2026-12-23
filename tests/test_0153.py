# SPDX-License-Identifier: GPL-3.0-only
"""0.15.3: one answer when several porches hear a knock, and an area name that leaves room for the channels.

Seen on air in December 2026: two porches in one town answered the same two knocks within a second of each other, and
one of them, with a over-long area name, said no channels were heard."""
import json
import subprocess
import threading
import time

import pytest

import porchlight.main as pm
import porchlight.porch as pc
from porchlight import speaker as sp
from porchlight.core import Store
from test_0152 import ASK_FORM, node
from test_porchlight import MANY, VIEW, FakePorch
from test_policy_transmissions import Companion, setup

SENTENCE = "Channels active in Example County, Indiana"
THEIRS = "@[Ann] 1/2 Welcome! Active near Elsewhere, IN: #test"


def lit(tmp_path, view=MANY, **cfg):
    s, porch, api = setup(tmp_path, view=view, **cfg)
    porch.quiet_air = lambda *a, **k: True
    return s, porch, [] if api is None else api


def texts(api):
    return [m["text"] for m in api.sent]


# ---- one knock, one answer ----

def test_an_answer_heard_during_the_quiet_wait_stops_this_one(tmp_path):
    s, porch, api = lit(tmp_path)
    porch.quiet_air = lambda *a, **k: s._note_other(THEIRS)   # what the real bug missed: checked before, not after
    s._answer("Ann", 1, "knock")
    assert api.sent == [] and not s.is_new_visitor("Ann")


def test_an_answer_heard_while_waiting_its_turn_stops_this_one(tmp_path):
    s, porch, api = lit(tmp_path, reply_base_seconds=1.0)
    threading.Timer(0.3, s._note_other, args=(THEIRS,)).start()
    t = time.time()
    s._answer("Ann", 0, "knock")
    assert api.sent == [] and time.time() - t < 0.9          # it stops at once, not at the end of its turn


@pytest.mark.parametrize("kind", ["names", "regions"])
def test_names_and_regions_are_checked_after_the_wait_too(tmp_path, kind):
    s, porch, api = lit(tmp_path)
    porch.quiet_air = lambda *a, **k: s._note_other("@[Ann] #x added to Porchlight Elsewhere, IN")
    if kind == "names":
        s._answer_names("Ann", 0, ["#x"], [{"name": "#x", "result": "named", "total": 3}])
    else:
        s._answer_regions("Ann", 0, [{"name": "in", "result": "known", "count": 3}])
    assert api.sent == []


def test_turns_are_a_set_time_plus_steps_for_hops_and_chance(tmp_path):
    s = sp.Speaker(tmp_path, FakePorch(), Store(), lambda: VIEW)
    for hops in (0, 1, 4):
        assert {s._turn(hops) for _ in range(400)} == {2 + 6 * (hops + r) for r in range(4)}
    assert max(s._turn(99) for _ in range(200)) <= 2 + 6 * (8 + 3)


def test_the_packet_log_is_read_every_second_while_an_answer_waits(tmp_path, monkeypatch):
    w = pm.Watcher(tmp_path)
    polls = []
    monkeypatch.setattr(w, "poll_once", lambda: polls.append(time.time()))
    monkeypatch.setattr(w, "refresh_sources", lambda: None)
    w.speaker.waiting = 1
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    time.sleep(2.6)
    n, w.running = len(polls), False
    t.join(5)
    assert n >= 2
    w.running, w.speaker.waiting = True, 0
    polls.clear()
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    time.sleep(2.6)
    n, w.running = len(polls), False
    t.join(5)
    assert n == 1


def test_waiting_is_counted_down_even_when_an_answer_fails(tmp_path):
    s, porch, api = lit(tmp_path)

    def boom(*a):
        assert s.waiting == 1
        raise RuntimeError("x")
    s._guarded(s._answering, None, boom)
    assert s.waiting == 0


# ---- two that started together: exactly one goes on ----

def both(tmp_path, first_a, first_b, parts_a, parts_b):
    out = []
    for name, mine, theirs in (("a", [first_a] + parts_a, first_b), ("b", [first_b] + parts_b, first_a)):
        d = tmp_path / name
        d.mkdir()
        s, porch, api = lit(d)
        real = porch.say

        def say(text, _real=real, _s=s, _theirs=theirs, **k):
            ok = _real(text, **k)
            if text.startswith("@["):
                _s._note_other("@[Ann] " + _theirs)            # the other's first post, heard just after ours went out
            return ok
        porch.say = say
        assert s._send_parts(mine, "Ann", s._answered("Ann", s.replied), 0)
        out.append(texts(api))
    return out


def test_the_longer_answer_goes_on_and_the_other_stops(tmp_path):
    a, b = both(tmp_path, "1/3 Welcome! Active near Springfield, IN: #test", "1/2 Welcome! No hashtag channels heard near X",
                ["2/3 #nei", "3/3 New in 3 days: #a"], ["2/2 New in 3 days: #a"])
    assert len(a) == 3 and len(b) == 1


@pytest.mark.parametrize("swap", [False, True])
def test_equal_answers_are_settled_the_same_way_on_both_porches(tmp_path, swap):
    x, y = "1/2 Welcome! Active near Alpha, IN: #test", "1/2 Welcome! Active near Beta, IN: #test"
    a, b = both(tmp_path, *((y, x) if swap else (x, y)), ["2/2 #a"], ["2/2 #b"])
    assert sorted((len(a), len(b))) == [1, 2] and (len(a) == 2) is (not swap)


def test_an_answer_to_an_earlier_ask_does_not_stop_this_one(tmp_path):
    s, porch, api = lit(tmp_path)
    s._note_other("@[Ann] 1/4 #a added to Porchlight Elsewhere, IN")   # her names, a moment ago; now she knocks
    s._answer("Ann", 0, "knock")
    assert len(api.sent) > 1


# ---- the area name ----

@pytest.mark.parametrize("name,said", [
    ("Springfield, IN", "Springfield, IN"), ("Rancho Santa Margarita, CA", "Rancho Santa Margarita, CA"),
    ("  Springfield,   IN ", "Springfield, IN"), ("Charter Township of Clinton, MI", "Charter Township of"),
    ("San Buenaventura (Ventura), CA", "San Buenaventura (Ventura)"), ("", ""), (None, ""),
    ("Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch", "Llanfairpwllgwyngyllgogery"),
    ("Åäöåäöåäöåäöåäö", "Åäöåäöåäöåäöå")])
def test_fit_area(name, said):
    assert pc.fit_area(name) == said and len(said.encode()) <= pc.AREA_MAX


def test_a_saved_sentence_is_replaced_by_the_looked_up_name_and_the_page_is_told(tmp_path):
    p = pc.Porch(tmp_path)
    p.s["auto_area"] = "Springfield, IN"
    p.configure({"area": SENTENCE}, None)
    assert p.area == p.view()["area"] == "Springfield, IN" and "too long" in p.view()["area_note"]
    p.configure({"area": "Shelbyville, IL"}, None)
    assert p.area == "Shelbyville, IL" and p.view()["area_note"] == ""
    p.s.pop("auto_area")
    p.configure({"area": SENTENCE}, None)                       # no location to look up: the start of what was typed
    assert p.area == "Channels active in Example" and p.area_note


@pytest.mark.parametrize("who", ["VISITOR1", "Visitor 2"])
def test_with_the_longest_area_the_first_post_still_names_a_channel(tmp_path, who):
    s, porch, api = lit(tmp_path, view=VIEW)
    porch.s["area"] = "Rancho Santa Margarita, CA"
    s._answer(who, 0, "knock")
    assert "#" in texts(api)[0]


@node
@pytest.mark.parametrize("button,area,saved", [
    ("save", SENTENCE, None), ("light", SENTENCE, None), ("save", "Åäöåäöåäöåäöåäö", None),
    ("off", SENTENCE, "Springfield, IL"), ("remove", SENTENCE, "Springfield, IL"),
    ("save", "Springfield, IN", "Springfield, IN"), ("light", "Rancho Santa Margarita, CA", "Rancho Santa Margarita, CA")])
def test_the_buttons_refuse_a_long_area_but_off_and_remove_always_work(button, area, saved):
    out = subprocess.run(["node", "-e", ASK_FORM(area), "--", json.dumps(
        {"button": button, "typed": "", "version": "1.1.5",
         "stored": {"region_scope": "", "api_token": "t", "area": "Springfield, IL"}})], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-800:]
    r = json.loads(out.stdout)
    if saved is None:
        assert r["writes"] == [] and "too long" in r["note"]
    else:
        assert r["writes"] and all(w["area"] == saved for w in r["writes"])
