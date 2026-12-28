"""The map, as part of the plugin's one page: the plugin's index of posts (Python, through openHop's API), and what the
page works out from it and from openHop's own list of nodes (the <map-math> block, run in node)."""
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from porchlight import mapindex
from porchlight.core import hashtag_secret
from test_review_fixes import grp_txt

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "plugin" / "ui" / "index.html"
NODE = shutil.which("node")
NOW = time.time()
ME = {"pk": "5A17" + "9" * 60, "name": "home", "lat": 39.80, "lon": -89.65, "rep": True, "me": True}
ADVERTS = [{"pubkey": "aa11" + "0" * 60, "node_name": "Downtown", "is_repeater": True, "contact_type": "Repeater",
            "latitude": 39.61, "longitude": -89.80, "last_seen": NOW},
           {"pubkey": "bb22" + "0" * 60, "node_name": "Northside", "is_repeater": True, "contact_type": "Repeater",
            "latitude": 39.79, "longitude": -89.74, "last_seen": NOW},
           {"pubkey": "cc33" + "0" * 60, "node_name": "Nowhere", "is_repeater": True, "contact_type": "Repeater",
            "latitude": 0.0, "longitude": 0.0, "last_seen": NOW}]


def index(tmp_path, posts, saved=(), **rec):
    """An index fed the way openHop's API feeds it: posts = [(age_s, channel, "Sender: text", path, packet_hash)]."""
    recs = [{"id": i, "timestamp": NOW - age, "type": 5, "route": 1, "rssi": -90, "snr": 5, "transmitted": 0,
             "is_duplicate": 0, "original_path": json.dumps(path), "upstream_hash": None, "packet_hash": ph,
             "payload": grp_txt(hashtag_secret(chan), text, int(NOW - age)).hex(), **rec}
            for i, (age, chan, text, path, ph) in enumerate(posts, 1)]
    chans = {}
    for chan in {p[1] for p in posts} | {m[1] for m in saved}:
        chans[chan] = {"name": chan, "kind": "hashtag", "first": NOW - 40 * 86400,
                       "msgs": [{"t": NOW - age, "sender": who, "text": "x", "path": json.dumps(path), "ph": ph}
                                for age, ch, who, path, ph in saved if ch == chan]}
    (tmp_path / "state.json").write_text(json.dumps({"channels": chans}))
    (tmp_path / "config.json").write_text(json.dumps({"ignore_names": ["WxBot"]}))
    ix = mapindex.Index(tmp_path)
    ix.calls = []
    ix.update(lambda start: ix.calls.append(start) or [r for r in recs if r["timestamp"] >= start])
    return ix


def mm(view, script, msgs=None):
    """Run the page's <map-math> block in node with openHop's adverts and the plugin's index; returns what `script` yields."""
    page = PAGE.read_text()
    block = page[page.index("// <map-math>"):page.index("// </map-math>")]
    src = (block + f"\nconst now = {NOW}, msgs = {json.dumps(msgs or [])};\n"
           f"MM.setNodes({json.dumps(ME)}, {json.dumps(ADVERTS)}.map(MM.nodeFrom)); MM.setIndex({json.dumps(view)});\n"
           f"console.log(JSON.stringify({script}));")
    out = subprocess.run([NODE, "-e", src], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout)


needs_node = pytest.mark.skipif(not NODE, reason="node not installed")


# ---- the plugin's index: through openHop's API, nothing but what the map needs -------------------------------------

def test_the_index_lists_the_newest_100_posts_of_a_channel_and_still_counts_them_all(tmp_path):
    ix = index(tmp_path, [(600 + i * 60, "#wx", f"Ann{i % 7}: hi {i}", ["AA"], f"P{i}") for i in range(150)])
    v = ix.view()
    assert len(v["posts"]) == 100 and v["cap"] == 100 and v["chans"] == ["#wx"]   # bounded, however busy the channel
    assert v["posts"][-1][0] == pytest.approx(NOW - 600, abs=2)                    # the newest are the ones kept
    assert sum(c for _, c in v["hours"]["by"]["#wx"]) == 150                       # and every post is still counted
    assert v["kept"]["#wx"][1] is True and v["log_from"] is None                   # the page is told older ones were left out
    assert len({p[2] for p in v["posts"]}) == 7                                    # seven senders, as numbers
    assert v["posts"] == sorted(v["posts"], key=lambda p: p[0]) and v["paths"] == ["AA"] and v["posts"][0][4] == 0   # each way in once
    assert ix.calls[0] == pytest.approx(NOW - mapindex.DAYS * 86400, abs=900)   # about a month, asked of openHop's API
    (tmp_path / "config.json").write_text(json.dumps({"per_channel": 30}))
    time.sleep(0.02); (tmp_path / "state.json").write_text((tmp_path / "state.json").read_text() + " ")
    assert len(ix.view()["posts"]) == 30                                           # the watcher's own per_channel setting


@needs_node
def test_counts_and_the_weekly_rhythm_stay_right_for_a_channel_with_more_than_100_posts(tmp_path):
    ix = index(tmp_path, [(600 + i * 60, "#wx", f"Ann{i % 7}: hi {i}", ["AA"], f"P{i}") for i in range(150)])
    a = mm(ix.view(), "MM.activity({ hours: 24, by: 'origin', now })")
    assert a["channels"] == [["#wx", 150]] and sum(s["total"] for s in a["spots"]) == 100 and a["partial"] == ["#wx"]
    assert sum(mm(ix.view(), "MM.pulse({ days: 2, now })")["bins"]["#wx"]) == 150


def test_no_text_and_no_names_of_people_are_in_the_index(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Zelda: hidden plans", ["AA"], "P1")], saved=[(7200, "#wx", "Quentin", ["BB"], "S1")])
    out = json.dumps(ix.view()).lower()
    assert "hidden" not in out and "zelda" not in out and "quentin" not in out and '"x"' not in out


def test_bots_porches_repeats_and_this_repeaters_own_packets(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1"), (50, "#wx", "WxBot: 72F", ["AA"], "P2"),
                          (40, "#wx", "Porchlight: 1/3 Busiest", ["AA"], "P3")])
    assert [p[3] for p in ix.view()["posts"]] == [0, 1, 1]
    assert index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1")], is_duplicate=1).view()["posts"] == []
    assert index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1")], rssi=0).view()["posts"] == []


def test_a_post_kept_in_both_places_counts_once_and_older_saved_posts_still_count(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1")],
               saved=[(60, "#wx", "Ann", ["AA"], "P1"), (45 * 86400, "#wx", "Bo", ["BB"], "OLD")])
    v = ix.view()
    assert len(v["posts"]) == 2 and v["paths"][v["posts"][0][4]] == "BB" and v["first"]["#wx"] == pytest.approx(NOW - 45 * 86400, abs=5)
    assert v["kept"]["#wx"][1] is False and v["hashes"] and v["log_from"] == pytest.approx(NOW - 60, abs=2)


def test_each_hashtag_channel_carries_its_public_secret_for_the_join_link(tmp_path):
    v = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1")]).view()
    assert v["secrets"] == {"#wx": hashtag_secret("#wx").hex()}


def test_a_newly_known_channel_names_posts_heard_before_it(tmp_path):
    recs = [{"id": 1, "timestamp": NOW - 3600, "type": 5, "route": 1, "rssi": -90, "is_duplicate": 0, "packet_hash": "N1",
             "original_path": '["AA"]', "payload": grp_txt(hashtag_secret("#new"), "Ann: early", int(NOW - 3600)).hex()}]
    (tmp_path / "state.json").write_text(json.dumps({"channels": {"#wx": {"name": "#wx", "kind": "hashtag", "msgs": []}}}))
    ix = mapindex.Index(tmp_path)
    assert ix.update(lambda start: recs, every=0) is False and ix.view()["posts"] == []
    time.sleep(0.02)
    (tmp_path / "state.json").write_text(json.dumps({"channels": {"#new": {"name": "#new", "kind": "discovered", "msgs": []}}}))
    assert ix.update(lambda start: recs, every=0) is True
    assert [ix.view()["chans"], len(ix.view()["posts"])] == [["#new"], 1]


def test_the_map_opens_no_port_and_reads_no_database():
    src = (ROOT / "porchlight" / "mapindex.py").read_text()
    assert not re.search(r"^\s*(import|from)\s+(sqlite3|http\.server|socketserver|socket)\b", src, re.M)
    manifest = json.loads((ROOT / "plugin" / "openhop-plugin.json").read_text())
    assert not [k for k in manifest["config"]["defaults"] if k.startswith("map_")]


def test_the_watcher_hands_its_records_over_so_no_packet_is_asked_for_twice(tmp_path):
    """After the first read of the log, the index takes what the watcher fetched for itself; it only reads the log
    again when a channel's name is found."""
    ix = index(tmp_path, [(600, "#wx", "Ann: hi", ["AA"], "P1")])
    asked = len(ix.calls)
    assert ix.update(lambda start: ix.calls.append(start) or [], every=0, catch_up=False) is False and len(ix.calls) == asked
    new = {"id": 9, "timestamp": NOW - 5, "type": 5, "route": 1, "rssi": -90, "is_duplicate": 0, "packet_hash": "P9",
           "original_path": '["BB"]', "payload": grp_txt(hashtag_secret("#wx"), "Bo: yo", int(NOW - 5)).hex()}
    assert ix.add([new]) is True and ix.add([new]) is False and len(ix.view()["posts"]) == 2


# ---- the page: one page, served by openHop, that works off-grid ------------------------------------------------------

def test_the_page_is_one_page_with_its_own_files():
    page = PAGE.read_text()
    assert "<iframe" not in page and "postMessage" not in page and "EventSource" not in page and ":8091" not in page
    assert 'src="assets/maplibre-gl.js"' in page and 'href="assets/maplibre-gl.css"' in page
    for f in ("maplibre-gl.js", "maplibre-gl.css"):
        assert (ROOT / "plugin" / "ui" / "assets" / f).is_file()
    # the only thing fetched from the internet is the map's background, and the page works without it
    hosts = set(re.findall(r'"https?://([a-z0-9.-]+)', page)) - {"local", "www.w3.org", "github.com", "mutiny19.github.io"}   # a namespace, and links
    assert hosts <= {"tiles.openfreemap.org", "openfreemap.org", "www.openmaptiles.org", "www.openstreetmap.org"}, hosts
    assert "baseFailed" in page and "@font-face" not in page
    assert "/api/adverts_by_contact_type" in page and "/api/filtered_packets" in page   # openHop's own feeds


def test_each_gzip_copy_of_a_page_file_matches_its_file():
    """openHop serves the .gz copy when there is one, so a stale copy would be the page people get."""
    import gzip
    ui = ROOT / "plugin" / "ui"
    copies = sorted(ui.rglob("*.gz"))
    assert {c.relative_to(ui).as_posix() for c in copies} == {"index.html.gz", "assets/maplibre-gl.js.gz", "assets/maplibre-gl.css.gz"}
    for c in copies:
        assert gzip.decompress(c.read_bytes()) == c.with_suffix("").read_bytes(), f"{c.name} is stale: run tools/compress_ui.py"
    shipped = (ROOT / "pyproject.toml").read_text()
    assert all(f"plugin/ui/{c.relative_to(ui).as_posix()}" in shipped for c in copies)


@needs_node
def test_bots_are_left_out_of_the_counts_and_counted_apart(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1"), (50, "#wx", "WxBot: 72F", ["AA"], "P2"),
                          (40, "#wx", "Bo: hey", ["BB", "AA"], "P3")])
    a = mm(ix.view(), "MM.activity({ hours: 24, by: 'origin', now })")
    assert a["channels"] == [["#wx", 2]] and a["bot_posts"] == 1 and a["bot_by_chan"] == {"#wx": 1}
    assert a["people_by_chan"] == {"#wx": 2} and a["last"]["#wx"] == pytest.approx(NOW - 40, abs=2)
    assert {s["name"]: s["total"] for s in a["spots"]} == {"Downtown": 1, "Northside": 1}


@needs_node
def test_the_glow_is_where_posts_start_or_every_repeater_they_passed(tmp_path):
    ix = index(tmp_path, [(40, "#wx", "Bo: hey", ["BB", "AA"], "P3"), (30, "#wx", "Cy: direct", [], "P4")])
    origin = mm(ix.view(), "MM.activity({ hours: 24, by: 'origin', now })")
    assert {s["name"]: s["total"] for s in origin["spots"]} == {"Northside": 1, "home": 1}
    route = mm(ix.view(), "MM.activity({ hours: 24, by: 'route', now })")
    assert {s["name"]: s["total"] for s in route["spots"]} == {"Northside": 1, "Downtown": 1, "home": 1}
    skip = mm(ix.view(), "MM.activity({ hours: 24, by: 'route', skip: true, now })")
    assert "Downtown" not in {s["name"] for s in skip["spots"]}
    earlier = mm(ix.view(), "MM.activity({ hours: 24, by: 'origin', ago: 48, now })")
    assert earlier["channels"] == [] and earlier["last"]["#wx"]


@needs_node
def test_the_pulse_has_posts_by_people_per_hour_and_when_each_channel_was_first_heard(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1"), (3 * 3600, "#wx", "Bo: hey", ["AA"], "P2"),
                          (50, "#wx", "WxBot: 72F", ["AA"], "P3")])
    p = mm(ix.view(), "MM.pulse({ days: 2, now, first: { '#wx': 5 } })")
    assert p["n"] == 48 and sum(p["bins"]["#wx"]) == 2 and p["bins"]["#wx"][-1] in (1, 0)
    assert p["people"] == {"#wx": 2} and p["first"]["#wx"] == 5 and p["secrets"]["#wx"] == hashtag_secret("#wx").hex()


@needs_node
def test_reach_draws_where_one_channel_went_and_stops_at_a_hop_it_cannot_name(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["BB", "AA"], "P1"), (50, "#wx", "Bo: yo", ["BB", "ZZ", "AA"], "P2"),
                          (40, "#other", "Cy: x", ["BB"], "P3")])
    r = mm(ix.view(), "MM.reach({ chan: '#wx', hours: 24, now })")
    assert r["posts"] == 2 and r["people"] == 2
    assert {x["name"]: x["n"] for x in r["repeaters"]} == {"Downtown": 2, "Northside": 1}   # past the unknown hop: nothing
    assert len(r["segments"]) == 2 and r["km"] == pytest.approx(24.7, abs=1.5)
    rt = mm(ix.view(), f"MM.routes({{ pk: '{'BB22' + '0' * 60}', hours: 24, now }})")
    assert rt["posts"] == 3 and rt["segments"]


@needs_node
def test_hop_distances_say_which_repeaters_are_within_the_porchs_reach(tmp_path):
    ix = index(tmp_path, [(60, "#wx", "Ann: hi", ["BB", "AA"], "P1"), (50, "#wx", "Bo: yo", ["BB"], "P2")])
    assert mm(ix.view(), "MM.hops({ now })")["hops"] == {"AA11" + "0" * 60: 1, "BB22" + "0" * 60: 1}


AREAS = [("@[Ann] Welcome! Porchlight shows busy channels near Springfield, IL.", "Springfield, IL"),
         ("#tornadowatch (heard for the first time near Cincinnati, OH)", "Cincinnati, OH"),
         ("#wx (heard again near Roanoke, VA after 9 days)", "Roanoke, VA"),
         ("@[Bo] #x added to Porchlight Allen County, IN, 4 msgs here", "Allen County, IN"),
         ("@[Bo] Already on Porchlight Leander, TX: #a, #b", "Leander, TX"),
         ("#meshnet (Northbridge, MA)", "Northbridge, MA")]


@needs_node
def test_porches_heard_on_air_are_read_from_what_they_post():
    msgs = [{"t": NOW - 60 - i, "sender": "Porchlight", "text": text, "path": ["AA"]} for i, (text, _) in enumerate(AREAS)]
    msgs += [{"t": NOW - 60, "sender": "Ann", "text": "near Fakeville, XX.", "path": ["AA"]},                       # a person
             {"t": NOW - 40 * 86400, "sender": "Porchlight", "text": "#x (heard for the first time near Oldtown, IN)", "path": ["AA"]},
             {"t": NOW - 30, "sender": "Porchlight", "text": "#x (heard for the first time near Hometown, IN)", "path": None}]  # ours
    ps = mm({"chans": [], "posts": []}, "MM.porches({ msgs, now, here: { area: 'Fishy, IN', lit: false } })", msgs)["porches"]
    assert ps[0]["here"] and ps[0]["area"] == "Fishy, IN" and not ps[0]["lit"] and ps[0]["place"]["name"] == "home"
    assert sorted(p["area"] for p in ps[1:]) == sorted(a for _, a in AREAS)
    assert all(p["place"] is None and p["through"] == "Downtown" and p["posts"] == 1 and p["hops"] == 1 for p in ps[1:])


@needs_node
def test_one_porch_heard_many_times_is_one_line_with_its_usual_repeater():
    msgs = [{"t": NOW - i * 60, "sender": "Porchlight", "text": "#x (heard for the first time near Springfield, IL)",
             "path": ["BB"] if i else ["AA"]} for i in range(4)]
    p, = mm({"chans": [], "posts": []}, "MM.porches({ msgs, now })", msgs)["porches"]
    assert p["posts"] == 4 and p["through"] == "Northside" and p["place"] is None and p["last"] == pytest.approx(NOW, abs=5)


@needs_node
def test_a_live_packet_from_openhop_is_placed_and_named(tmp_path):
    v = index(tmp_path, [(60, "#wx", "Ann: hi", ["AA"], "P1")]).view()
    h = next(iter(v["hashes"]))
    rec = {"id": 9, "timestamp": NOW, "type": 5, "route": 1, "rssi": -80, "snr": 4, "transmitted": 1, "is_duplicate": 0,
           "original_path": '["BB","AA"]', "payload": h.lower() + "00ff", "packet_hash": "X"}
    advert = {"id": 10, "timestamp": NOW, "type": 4, "route": 1, "rssi": -80, "snr": 4, "transmitted": 0, "is_duplicate": 0,
              "original_path": "[]", "payload": "bb22" + "0" * 60 + "ffff"}
    own = {"id": 11, "timestamp": NOW, "type": 5, "route": 1, "rssi": 0, "snr": 0, "transmitted": 1, "original_path": None, "payload": "aabb"}
    e, a, o = mm(v, f"[{json.dumps(rec)}, {json.dumps(advert)}, {json.dumps(own)}].map(r => MM.build(r, {json.dumps(v['hashes'])}))")
    assert e["type"] == "CHAN" and e["chan"] == "#wx" and e["relayed"] and not e["tx"]
    assert [(s["name"], s["sure"]) for s in e["hops"]] == [("Northside", True), ("Downtown", True)]
    assert a["type"] == "ADVERT" and a["origin"]["name"] == "Northside" and o["tx"] is True


@needs_node
def test_a_knock_its_answer_and_what_another_porch_teaches_are_told_apart():
    """The page's biggest moments: who is speaking in #porchlight decides what is shown and drawn."""
    page = PAGE.read_text()
    a, b = page.index("const asksPorch = "), page.index("// what happened lately")
    src = (page[page.index("// <map-math>"):page.index("// </map-math>")] + page[a:b] + """
      const areaIn = MM.areaOf;   // the page's own reads the other posts too (test_0154)
      const say = m => [talkKind(m), namesIn(m.text)];
      console.log(JSON.stringify([say({ sender: "Ann", text: "porchlight", path: ["AA"] }), say({ sender: "Ann", text: "#mytown", path: [] }),
        say({ sender: "Porchlight", text: "1/3 Busiest: #wx 4", path: null }),
        say({ sender: "Porchlight", text: "#tornadowatch (heard for the first time near Cincinnati, OH)", path: ["AA"] }),
        say({ sender: "Porchlight", text: "@[Bo] Welcome!", path: ["AA"] }),
        say({ sender: "Ann", text: "is porchlight working tonight?", path: ["AA"] })]));""")
    out = subprocess.run([NODE, "-e", src], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-600:]
    knock, name, mine, taught, other, chat = json.loads(out.stdout)
    assert chat[0] == ["chat", "Said in #porchlight"]            # conversation is not a knock
    assert knock[0] == ["knock", "Knock at the porch"] and name[0][0] == "knock" and name[1] == ["#mytown"]
    assert mine[0] == ["reply", "Your porch answered"]
    assert taught[0] == ["other", "Learned from the porch near Cincinnati, OH"] and taught[1] == ["#tornadowatch"]
    assert other[0] == ["other", "Another porch answered"] and other[1] == []
    assert 'id="splash"' in page and 'id="moments"' in page and "function porchMoments" in page


@needs_node
def test_choosing_a_region_scope_says_plainly_how_far_the_porchs_posts_would_go():
    """None is the default and reaches the most people; a region is judged from what openHop knows."""
    page = PAGE.read_text()
    a, b = page.index("const regionName = "), page.index("SHEETS.home = () => {")
    block = page[a:b]
    block = block[:block.index("function openhopRegions")] + block[block.index("// What choosing a region"):]
    src = ("""const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`, runtime = () => ({ regions: { top: [{ name: "us-in", count: 4 }] } });
      const OH = { keys: [{ name: "us-in", allow: true }, { name: "us-oh", allow: true }, { name: "closed", allow: false }], nb: [["*", "us-in"], ["us-ky"]] };
      """ + block + """
      console.log(JSON.stringify(["", "us-in", "#us-oh", "us-ky", "closed"].map(scopeReach)));""")
    out = subprocess.run([NODE, "-e", src], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-600:]
    none, good, lonely, absent, denied = json.loads(out.stdout)
    assert not none["bad"] and "every repeater" in none["text"] and "default" in none["text"]
    assert not good["bad"] and "1 of 2 neighbors" in good["text"] and "4 messages tagged us-in" in good["text"]
    assert "never changes what the porch hears" in good["text"]
    assert lonely["bad"] and "None of the 2 neighbors" in lonely["text"] and "would stop at this repeater" in lonely["text"]
    assert absent["bad"] and "doesn't carry us-ky" in absent["text"] and "in openHop" in absent["text"]
    assert denied["bad"] and "set to deny" in denied["text"]


def test_a_region_the_owner_adds_is_learned_like_one_sent_on_air(tmp_path):
    from porchlight.mapindex import Feed as Map
    from porchlight.regions import Regions

    class Api:   # openHop's answers from its direct neighbours
        calls = 0

        def call(self, method, path, **q):
            Api.calls += 1
            assert (method, path) == ("GET", "/api/neighbor_scopes")
            return {"aa11": {"scopes": "*,us-oh,us-in", "status": "ok"}, "bb22": {"scopes": "", "status": "ok"}, "cc33": None}

    class W:   # just enough of the watcher
        data, running, cfg = tmp_path, True, {"regions_added": ["us-in", "bad name!", 7]}
        regions = Regions(tmp_path / "regions.json")
        store = type("S", (), {"dirty": False})()
        porch = type("P", (), {"api": Api()})()

    m = Map(W)
    m.learn_regions()
    assert list(W.regions.learned) == ["us-in"] and W.store.dirty        # tested and remembered; the rest are not names
    W.store.dirty = False
    m.learn_regions()
    assert not W.store.dirty and len(W.regions.learned) == 1            # once, not on every pass
    # region names a neighbour carries are read from openHop (which asks them itself) and kept as names to try
    m.learn_from_neighbours()
    assert list(W.regions.learned) == ["us-in", "us-oh"] and W.store.dirty
    m.learn_from_neighbours()
    assert Api.calls == 1                                                 # at most every ten minutes
