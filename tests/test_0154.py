# SPDX-License-Identifier: GPL-3.0-only
"""0.15.4: other porches are listed by the area they name, never drawn at a repeater that passed their posts on.

Seen in December 2026: owners in one town saw porches on repeaters that had none. One porch with a long area name
showed as three, one of them at a repeater picked from several with the same short id."""
import json
import re

from test_map import ADVERTS, NOW, PAGE, mm, needs_node

EMPTY = {"chans": [], "posts": []}
LONG = "Channels active in Example County, Indiana"[:40]


def post(text, path=("AA",), age=60):
    return {"t": NOW - age, "sender": "Porchlight", "text": text, "path": list(path)}


def heard(msgs, extra="", hours=""):
    return mm(EMPTY, f"({extra} MM.porches({{ msgs, now {hours} }}).porches)", msgs)


@needs_node
def test_cut_off_names_are_one_porch():
    ps = heard([post("@[Ann] 1/2 Welcome! No hashtag channels heard near " + LONG[:22], age=90),
                post("@[Christopher] 1/2 Welcome! No hashtag channels heard near " + LONG[:19], age=80),
                post(f"#alerts ({LONG})", age=70)])
    assert [(p["area"], p["posts"]) for p in ps] == [(LONG, 3)]


@needs_node
def test_cut_off_names_with_no_whole_one_are_still_one_porch():
    ps = heard([post("Active near Spring"), post("Active near Springfie", age=70)])
    assert [(p["area"], p["posts"]) for p in ps] == [("Springfie", 2)]


@needs_node
def test_a_whole_name_that_starts_another_is_its_own_porch():
    ps = heard([post("@[Ann] 1/2 Welcome! Active near Spring: #test"), post("@[Bo] 1/2 Welcome! Active near Springfield, IL: #test")])
    assert sorted(p["area"] for p in ps) == ["Spring", "Springfield, IL"]


@needs_node
def test_no_other_porch_has_a_place_and_an_uncertain_repeater_isnt_named():
    twin = json.dumps({**ADVERTS[0], "pubkey": "aa99" + "0" * 60, "node_name": "Twin"})
    me = '{"pk":"5A17' + "9" * 60 + '","name":"home","lat":39.80,"lon":-89.65,"rep":true,"me":true}'
    both = f"MM.setNodes({me}, {json.dumps(ADVERTS)}.concat([{twin}]).map(MM.nodeFrom)),"
    text = "@[Ann] 1/2 Welcome! Active near Springfield, IL: #test"
    p, = heard([post(text, ["AA", "BB"])], both)       # AA fits two repeaters
    assert p["place"] is None and p["through"] is None and p["hops"] == 2
    p, = heard([post(text, ["AA11", "BB"])], both)     # a longer id fits one
    assert p["place"] is None and p["through"] == "Downtown"
    p, = heard([post(text, ["EE", "BB"])])             # first repeater unknown: the second isn't named in its place
    assert p["place"] is None and p["through"] is None
    p, = heard([post(text, [])])
    assert p["place"] is None and p["through"] is None and p["hops"] == 0


@needs_node
def test_a_name_not_heard_for_a_week_is_gone():
    ps = heard([post("#x (Oldname, IN)", age=8 * 86400), post("#x (Newname, IN)", age=6 * 86400)])
    assert [p["area"] for p in ps] == ["Newname, IN"]


def test_the_map_draws_no_marker_for_another_porch():
    page = PAGE.read_text()
    assert 'marker("porch' not in page and 'data-layer="porches"' not in page and "layers.porches" not in page
    assert len(re.findall(r"new maplibregl\.Marker\(", page)) == 2   # this repeater's house, and the card beside it when dark


def test_an_old_post_is_not_announced_as_a_porch_just_heard():
    page = PAGE.read_text()
    body = page[page.index("async function loadPorches()"):page.index("async function loadPorches()") + 1200]
    assert "Date.now() / 1000 - p.last < 300" in body and "for (const a of lately)" in body


def test_open_dropdown_lists_follow_the_theme():
    page = PAGE.read_text()
    assert ":root[data-theme=dark] { color-scheme:dark; }" in page
    assert "option { background:var(--paper); color:var(--ink); }" in page
