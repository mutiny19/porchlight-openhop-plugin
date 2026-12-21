# SPDX-License-Identifier: GPL-3.0-only
"""0.14.3: two ways a post could still go out unscoped without warning, found in the catalogue review of 0.14.2."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import porchlight.porch as pc
from test_0130 import Recorder, SCOPE_HARNESS

ROOT = Path(__file__).resolve().parents[1]
IN_KEY = hashlib.sha256(b"#in").digest()[:16].hex()


class Endpoint(Recorder):
    """An openHop Repeater at an address, as the plugin's API client presents it (base, token)."""

    def __init__(self, base, version, token="t"):
        super().__init__(version)
        self.base, self.token = base, token


def porch(tmp_path, api, **cfg):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 30, **cfg}, api)
    p.s.update(lit=True, port=5060)
    p.quiet_air = lambda *a, **k: None
    p.check = lambda: True
    return p


# 1. A lone "#" is not a blank field
@pytest.mark.parametrize("setting", ["#", " # ", "#   "])
@pytest.mark.parametrize("version", ["1.1.4", "1.1.5", None])
def test_a_lone_hash_does_not_clear_the_region_and_pauses_sending(tmp_path, setting, version):
    p = porch(tmp_path, Recorder(version), region_scope=setting)
    assert p.say("hello") is False and p.api.bodies == []          # nothing goes out, scoped or not
    assert "isn't a region name" in p.view()["scope_problem"]       # and the porch page says why
    assert pc.scope_problem(setting, version) and pc.scope_key(setting) is None


@pytest.mark.parametrize("setting", ["", "   ", None])
def test_only_a_blank_field_means_no_region(tmp_path, setting):
    p = porch(tmp_path, Recorder("1.1.4"), region_scope=setting)
    assert p.say("hello") and "flood_scope_key" not in p.api.bodies[0] and p.view()["scope_problem"] is None


def test_hash_east_still_works(tmp_path):
    p = porch(tmp_path, Recorder("1.1.5"), region_scope="#in")
    assert p.say("hello") and p.api.bodies[0]["flood_scope_key"] == IN_KEY


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_the_page_refuses_to_save_a_lone_hash():
    page = (ROOT / "plugin" / "ui" / "index.html").read_text()
    block = page[page.index("// <porch-form>"):page.index("// </porch-form>")]
    cases = [[s, "1.1.5"] for s in ["#", " # ", "", "  ", "#in"]]
    out = json.loads(subprocess.run(["node", "-e", SCOPE_HARNESS.replace("BLOCK", block), "--", json.dumps(cases)],
                                    capture_output=True, text=True, check=True).stdout)
    assert ["isn't a region name" in e for e in out[:2]] == [True, True] and out[2:] == ["", "", ""]


# 2. Another api_base is another Repeater
def test_a_new_api_base_is_asked_for_its_own_version_before_anything_is_sent(tmp_path):
    new = Endpoint("http://repeater-a:8000", "1.1.5")
    p = porch(tmp_path, new, region_scope="in")
    assert p.say("one") and new.bodies[0]["flood_scope_key"] == IN_KEY and p.view()["repeater_version"] == "1.1.5"

    old = Endpoint("http://repeater-b:8000", "1.1.4")              # the owner points Porchlight at a 1.1.4 Repeater
    p.configure({"max_posts_per_hour": 30, "region_scope": "in"}, old)
    assert p.say("two") is False and old.bodies == []               # it is asked first, and nothing is sent to it
    assert old.stats_reads == 1
    v = p.view()
    assert v["repeater_version"] == "1.1.4" and "needs openHop Repeater 1.1.5" in v["scope_problem"]


def test_a_new_api_base_that_cannot_be_read_sends_nothing(tmp_path):
    p = porch(tmp_path, Endpoint("http://repeater-a:8000", "1.1.5"), region_scope="in")
    assert p.say("one")
    down = Endpoint("http://repeater-c:8000", Exception)
    p.configure({"max_posts_per_hour": 30, "region_scope": "in"}, down)
    assert p.say("two") is False and down.bodies == []
    assert "this one is unknown" in p.view()["scope_problem"]     # not the version of the Repeater before it


def test_a_changed_token_is_treated_the_same_way(tmp_path):
    p = porch(tmp_path, Endpoint("http://repeater-a:8000", "1.1.5", token="one"), region_scope="in")
    assert p.say("one")
    again = Endpoint("http://repeater-a:8000", "1.1.4", token="two")
    p.configure({"max_posts_per_hour": 30, "region_scope": "in"}, again)
    assert p.say("two") is False and again.bodies == [] and again.stats_reads == 1


def test_saving_other_settings_does_not_ask_openhop_again(tmp_path):
    """A settings save hands the porch a fresh client for the same Repeater: the version read stays good."""
    first = Endpoint("http://repeater-a:8000", "1.1.5")
    p = porch(tmp_path, first, region_scope="in")
    assert p.say("one") and first.stats_reads == 1
    same = Endpoint("http://repeater-a:8000", "1.1.5")
    p.configure({"max_posts_per_hour": 30, "region_scope": "in", "top_count": 7}, same)
    assert p.say("two") and same.bodies[0]["flood_scope_key"] == IN_KEY and same.stats_reads == 0
