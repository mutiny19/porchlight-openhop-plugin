"""Regression tests for the second catalogue review (openhop-plugin-catalogue PR #58, on 0.11.1): settings missing at
startup, Turn off racing a send, requested parts and the hourly cap, and Remove keeping explicit failures.
No radio, no openHop, no network."""

from __future__ import annotations

import json
import threading
import time

from porchlight import main as pm
from porchlight import porch as pc
from porchlight import speaker as sp
from porchlight.core import Store

from test_review_fixes import KEY_A, FakeApi, rec


# ---- 1. settings missing at cold start ----

def _install_with_private_history(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"private": [{"name": "Fam", "secret": KEY_A}]}))
    w = pm.Watcher(tmp_path)
    w.load_state()
    w.reload_config()
    w.store.add(rec(1, KEY_A, "Ann: hi"))
    w.save(force=True)
    return cfg


def test_missing_settings_at_cold_start_keep_private_history(tmp_path):
    cfg = _install_with_private_history(tmp_path)
    cfg.unlink()  # the settings file is gone as Porchlight starts
    w = pm.Watcher(tmp_path)
    w.load_state()  # the order Watcher.run uses: state, then settings, then a save
    assert w.reload_config() is False
    w.store.dirty = True
    w.save(force=True)
    saved = json.loads((tmp_path / "state.json").read_text())
    fam = [c for c in saved["channels"] if c["key"] == "private:Fam"]
    assert fam and fam[0]["msgs"] and fam[0]["secret"] == KEY_A  # history and key kept on disk
    assert "private:Fam" in w.store.channels


def test_missing_settings_are_read_again_and_shown_on_the_page(tmp_path):
    cfg = _install_with_private_history(tmp_path)
    good = cfg.read_text()
    cfg.unlink()
    w = pm.Watcher(tmp_path)
    w.load_state()
    for _ in range(3):
        assert w.reload_config() is False
    assert "missing" in w.cfg_error
    cfg.write_text(good)  # back again
    assert w.reload_config() is True and w.cfg_error == ""
    assert w.store.channels["private:Fam"].msgs


def test_a_state_without_settings_history_is_still_a_fresh_install(tmp_path):
    # A fresh install writes state.json before the page ever saves settings: that is not an "existing install".
    w = pm.Watcher(tmp_path)
    w.load_state()
    assert w.reload_config() is True and w.cfg == {}
    w.store.dirty = True
    w.save(force=True)
    w2 = pm.Watcher(tmp_path)
    w2.load_state()
    assert w2.reload_config() is True  # still applies the empty first-run settings


def test_settings_removed_while_running_keep_the_last_good_ones(tmp_path):
    cfg = _install_with_private_history(tmp_path)
    w = pm.Watcher(tmp_path)
    w.load_state()
    w.reload_config()
    cfg.unlink()
    w.cfg_mtime = None
    assert w.reload_config() is False and "private:Fam" in w.store.channels


# ---- 2. Turn off cancels sends already inside the guard ----

class GatedApi(FakeApi):
    def __init__(self):
        super().__init__()
        self.sends = []

    def call(self, method, path, body=None, **q):
        if path == "/api/companion/send_channel_message":
            self.sends.append((body or {}).get("text"))
            return {"sent": True}
        return super().call(method, path, body, **q)


def _porch_with_slow_slot_read(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 30}, GatedApi())
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a: None
    inside, release = threading.Event(), threading.Event()

    def slow_check():  # the real guard checks lit, then blocks on the companion's channel read
        if not p.lit:
            return False
        inside.set()
        release.wait(5)
        return True

    p.check = slow_check
    return p, inside, release


def test_turn_off_cancels_a_send_already_inside_the_guard(tmp_path):
    p, inside, release = _porch_with_slow_slot_read(tmp_path)
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("ok", p.say("hello")))
    t.start()
    assert inside.wait(5)
    p.go_dark("Turned off by its owner")  # the main loop acknowledges Turn off
    release.set()
    t.join(5)
    assert out["ok"] is False and p.api.sends == []


def test_turn_off_then_light_again_still_cancels_the_old_send(tmp_path):
    p, inside, release = _porch_with_slow_slot_read(tmp_path)
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("ok", p.say("hello")))
    t.start()
    assert inside.wait(5)
    p.go_dark("Turned off by its owner")
    p.s.update(lit=True)  # lit again before the old worker wakes
    release.set()
    t.join(5)
    assert out["ok"] is False and p.api.sends == []


def test_turn_off_cancels_an_answer_asked_before_it(tmp_path):
    # The speaker hands say() the generation from when the answer was asked: later parts and a re-light don't revive it.
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 30}, GatedApi())
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a: None
    p.check = lambda: p.lit
    gen = p.dark_gen
    assert p.say("part 1", gen=gen)
    p.go_dark("Turned off by its owner")
    p.s.update(lit=True)
    assert not p.say("part 2", gen=gen)
    assert p.api.sends == ["part 1"]
    assert p.say("a new answer")  # one asked after the re-light goes out


def test_the_speaker_carries_the_generation_into_its_answer_threads(tmp_path):
    got = []

    class P:
        lit, area, dark_gen = True, "", 7

        def say(self, text, **k):
            got.append(k.get("gen"))
            return True

        def budget(self, tag=""):
            return 200

    s = sp.Speaker(tmp_path, P(), Store(), lambda: {})
    s._spawn(s._post, "hi")
    for _ in range(50):
        if got:
            break
        time.sleep(0.02)
    assert got == [7]


# ---- 3. requested parts wait their turn and respect the cap ----

def test_a_requested_part_cannot_take_an_answers_remaining_budget(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 2}, GatedApi())
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a: None
    p.check = lambda: True
    s = sp.Speaker(tmp_path, p, Store(), lambda: {})
    after_part1, go_on = threading.Event(), threading.Event()
    real_post = s._post

    def post(text, sender="", quiet=5.0, **k):
        ok = real_post(text, sender, quiet)  # no turn to wait for here
        if text.startswith("@[Ann]"):  # pause the answer after part 1
            after_part1.set()
            go_on.wait(5)
        return ok

    s._post = post
    answer = threading.Thread(target=s._send_parts, args=(["part one 1/2", "part two 2/2"], "Ann", lambda: False, 0))
    answer.start()
    assert after_part1.wait(5)
    repeat = threading.Thread(target=s._resend_part, args=("part one 1/2", "Bob"))
    repeat.start()  # "porchlight 1 of 2" arrives mid-answer
    time.sleep(0.2)
    assert p.api.sends == ["@[Ann] part one 1/2"]  # the repeat waits its turn
    go_on.set()
    answer.join(5)
    repeat.join(5)
    assert p.api.sends == ["@[Ann] part one 1/2", "part two 2/2"]  # the answer finished; the repeat was held


def test_a_requested_part_goes_out_when_the_cap_allows(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 5}, GatedApi())
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a: None
    p.check = lambda: True
    s = sp.Speaker(tmp_path, p, Store(), lambda: {})
    assert s._resend_part("part two 2/2", "Bob")
    assert p.api.sends == ["@[Bob] part two 2/2"]


# ---- 4. Remove keeps explicit failures (backend; the page's fallback is in test_ui_tokens.py) ----

class HostApi(FakeApi):
    """Delete can drop the companion from openHop's list in memory and still fail to save (the host bug)."""

    def __init__(self, uptime=1e6, **k):
        super().__init__(**k)
        self.uptime = uptime

    def call(self, method, path, body=None, **q):
        if path == "/api/stats":
            self.calls.append((method, path))
            return {"uptime_seconds": self.uptime}
        return super().call(method, path, body, **q)


SAVE_FAILED = pc.PorchError("Failed to save configuration to file")


def test_remove_keeps_a_failed_delete_and_what_it_needs_to_retry(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({}, HostApi(companions=[pc.IDENTITY], delete_error=SAVE_FAILED, gone_after_delete=True))
    p.remove()
    step = p.s["steps"][0]
    assert not step["ok"] and "Failed to save configuration" in step["text"] and "restart openHop" in step["text"]
    assert p.s["remove_pending"]["name"] == pc.IDENTITY
    saved = json.loads((tmp_path / "porch.json").read_text())
    assert saved["remove_pending"]  # survives a Porchlight restart
    assert p.view()["remove_pending"]  # the page sees it too


def test_a_retry_before_openhop_restarts_tries_the_delete_again(tmp_path):
    p = pc.Porch(tmp_path)
    api = HostApi(companions=[pc.IDENTITY], delete_error=SAVE_FAILED, gone_after_delete=True)
    p.configure({}, api)
    p.remove()
    api.calls.clear()
    p.remove()  # the list is empty now, but openHop hasn't restarted: not proof
    assert ("DELETE", "/api/delete_identity") in api.calls
    assert not p.s["steps"][0]["ok"] and p.s["remove_pending"]


def test_a_retry_whose_delete_succeeds_clears_the_failure(tmp_path):
    p = pc.Porch(tmp_path)
    api = HostApi(companions=[pc.IDENTITY], delete_error=SAVE_FAILED, gone_after_delete=False)
    p.configure({}, api)
    p.remove()
    api.delete_error, api.gone_after_delete = None, True
    p.remove()
    assert p.s["steps"][0]["ok"] and not p.s["remove_pending"]


def test_after_openhop_restarts_an_empty_list_counts_as_removed(tmp_path):
    p = pc.Porch(tmp_path)
    api = HostApi(companions=[pc.IDENTITY], delete_error=SAVE_FAILED, gone_after_delete=True)
    p.configure({}, api)
    p.remove()
    p.s["remove_pending"]["at"] -= 600  # the failure was ten minutes ago
    api.uptime = 20  # openHop restarted since and reloaded its saved config: no companion
    api.calls.clear()
    p.remove()
    assert p.s["steps"][0]["ok"] and "restarted" in p.s["steps"][0]["text"] and not p.s["remove_pending"]
    assert ("DELETE", "/api/delete_identity") not in api.calls


def test_a_companion_still_listed_after_a_delete_is_a_failure(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({}, HostApi(companions=[pc.IDENTITY], gone_after_delete=False))
    p.remove()
    assert not p.s["steps"][0]["ok"] and p.s["remove_pending"]


def test_the_pages_fallback_delete_clears_the_backends_failure(tmp_path):
    p = pc.Porch(tmp_path)
    api = HostApi(companions=[pc.IDENTITY], delete_error=SAVE_FAILED, gone_after_delete=True)
    p.configure({}, api)
    p.remove()
    p.configure({"remove_confirmed_at": time.time() + 1}, api)  # the page removed it with the owner's sign-in
    api.calls.clear()
    p.remove()
    assert p.s["steps"][0]["ok"] and ("DELETE", "/api/delete_identity") not in api.calls


def test_a_refused_token_still_hands_over_to_the_page(tmp_path):
    import urllib.error
    p = pc.Porch(tmp_path)
    p.configure({}, HostApi(companions=[pc.IDENTITY],
                            delete_error=urllib.error.HTTPError("http://x", 403, "Forbidden", {}, None)))
    p.remove()
    assert p.s["steps"][0]["token_refused"] and p.s["remove_pending"]


def test_an_announcement_cannot_take_an_answers_remaining_budget(tmp_path):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 2}, GatedApi())
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a: None
    p.check = lambda: True
    s = sp.Speaker(tmp_path, p, Store(), lambda: {})
    s.cfg = {**getattr(s, "cfg", {}), "announce_delay_min": 0, "announce_delay_max": 0}
    after_part1, go_on = threading.Event(), threading.Event()
    real_post = s._post

    def post(text, sender="", quiet=5.0, **k):
        ok = real_post(text, sender, quiet)  # no turn to wait for here
        if text.startswith("@[Ann]"):
            after_part1.set()
            go_on.wait(5)
        return ok

    s._post = post
    answer = threading.Thread(target=s._send_parts, args=(["part one 1/2", "part two 2/2"], "Ann", lambda: False, 0))
    answer.start()
    assert after_part1.wait(5)
    s.pending.add("#newchan")
    ann = threading.Thread(target=s._announce, args=("#newchan", time.time()))
    ann.start()
    time.sleep(0.2)
    go_on.set()
    answer.join(5)
    ann.join(5)
    assert p.api.sends == ["@[Ann] part one 1/2", "part two 2/2"]
