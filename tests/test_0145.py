# SPDX-License-Identifier: GPL-3.0-only
"""0.14.5: the region that was checked is the region a post is sent with (catalogue review of 0.14.4).

The settings could be read again while the last /api/stats answer was on its way: the region before was the one
checked, the region after was the one used, and one that isn't a region has no key, so the post went out unscoped.
"""
import hashlib
import json
import os
import threading

import pytest

import porchlight.main as pm
from test_0130 import Recorder


def key(name):
    return hashlib.sha256(b"#" + name.encode()).digest()[:16].hex()


class HeldLast(Recorder):
    """A Repeater whose second /api/stats answer (the one right before sending) waits until released."""
    base = "http://127.0.0.1:8000"

    def __init__(self):
        super().__init__("1.1.5")
        self.asked, self.release = threading.Event(), threading.Event()

    def call(self, method, path, body=None, **q):
        out = super().call(method, path, body, **q)
        if path == "/api/stats" and self.stats_reads == 2:
            self.asked.set()
            assert self.release.wait(10), "the held answer was never released"
        return out


def watcher(tmp_path, monkeypatch, region):
    api = HeldLast()
    monkeypatch.setattr(pm, "Api", lambda *a, **k: api)
    w = pm.Watcher(tmp_path)
    settings(w, region)
    p = w.porch
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a, **k: None
    p.check = lambda: True
    return w, p, api


def settings(w, region):
    """Save the settings and have the Watcher read them, as its loop does."""
    before = w.cfg_mtime or 1_000_000_000
    w.cfg_path.write_text(json.dumps({"api_token": "t", "api_base": HeldLast.base, "max_posts_per_hour": 30,
                                      "region_scope": region}))
    os.utime(w.cfg_path, (before + 10, before + 10))
    assert w.reload_config() is True


def reply_while_settings_change(w, p, api, region):
    pending = {}
    t = threading.Thread(target=lambda: pending.update(sent=p.say("a reply in preparation")))
    t.start()
    assert api.asked.wait(10)       # the last check before sending is waiting for the Repeater's answer
    settings(w, region)
    api.release.set()
    t.join(10)
    assert not t.is_alive()
    return pending["sent"]


@pytest.mark.parametrize("after", ["#", "east!", "##in", "$private", "west", ""])
def test_a_reply_is_dropped_when_the_region_changes_during_the_last_check(tmp_path, monkeypatch, after):
    w, p, api = watcher(tmp_path, monkeypatch, "east")
    assert reply_while_settings_change(w, p, api, after) is False
    assert api.bodies == []                                      # nothing went out, scoped or unscoped


@pytest.mark.parametrize("after", ["#", "east!"])
def test_an_invalid_region_keeps_stopping_posts_afterwards(tmp_path, monkeypatch, after):
    w, p, api = watcher(tmp_path, monkeypatch, "east")
    reply_while_settings_change(w, p, api, after)
    assert p.say("next") is False and api.bodies == []
    assert "isn't a region name" in p.view()["scope_problem"]


@pytest.mark.parametrize("after,scope", [("west", key("west")), ("", None)])
def test_the_next_post_uses_the_new_setting(tmp_path, monkeypatch, after, scope):
    w, p, api = watcher(tmp_path, monkeypatch, "east")
    reply_while_settings_change(w, p, api, after)
    assert p.say("next") and [b.get("flood_scope_key") for b in api.bodies] == [scope]


def test_a_reload_that_leaves_the_region_alone_does_not_cost_the_reply(tmp_path, monkeypatch):
    w, p, api = watcher(tmp_path, monkeypatch, "east")
    assert reply_while_settings_change(w, p, api, "east") is True
    assert [b.get("flood_scope_key") for b in api.bodies] == [key("east")]
