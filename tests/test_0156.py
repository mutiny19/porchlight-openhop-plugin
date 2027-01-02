"""0.15.6: the map names a passing post by its one-byte channel code. Public had no code in the table, so its posts
showed as an unknown channel; and a code shared by two channels named neither."""
import hashlib
import json
import time

from porchlight import mapindex
from porchlight.core import PUBLIC_SECRET, hashtag_secret

NOW = time.time()


def code(secret: bytes) -> str:
    return hashlib.sha256(secret).hexdigest()[:2].upper()


def shared_pair():
    """Two hashtag names whose one-byte codes are the same."""
    seen = {}
    for i in range(5000):
        n = f"#ch{i}"
        c = code(hashtag_secret(n))
        if c in seen:
            return seen[c], n, c
        seen[c] = n
    raise AssertionError("no pair found")


def index(tmp_path, chans):
    (tmp_path / "state.json").write_text(json.dumps({"channels": chans}))
    (tmp_path / "config.json").write_text("{}")
    ix = mapindex.Index(tmp_path)
    assert ix.load_porch()
    return ix


def chan(name, kind, posts, age=3600):
    return {"name": name, "kind": kind, "msgs": [{"t": NOW - age - i, "sender": "Ann", "text": "hi", "path": []} for i in range(posts)]}


def test_public_has_its_code_so_its_posts_are_named(tmp_path):
    v = index(tmp_path, [chan("Public", "public", 3), chan("#wx", "hashtag", 2)]).view()
    assert v["hashes"][code(bytes.fromhex(PUBLIC_SECRET))] == ["Public"]
    assert "Public" not in v["chans"] and "Public" not in v["secrets"]     # named, but still not indexed


def test_without_a_public_channel_nothing_is_added(tmp_path):
    v = index(tmp_path, [chan("#wx", "hashtag", 2)]).view()
    assert code(bytes.fromhex(PUBLIC_SECRET)) not in v["hashes"]


def test_a_private_channel_still_gets_no_name_on_the_map(tmp_path):
    v = index(tmp_path, [chan("Family", "private", 9), chan("#wx", "hashtag", 2)]).view()
    assert "Family" not in json.dumps(v)


def test_a_shared_code_goes_to_the_channel_with_nearly_all_the_posts(tmp_path):
    a, b, c = shared_pair()
    v = index(tmp_path, [chan(a, "hashtag", 40), chan(b, "discovered", 2)]).view()
    assert v["hashes"][c] == sorted([a, b]) and v["likely"] == {c: a}


def test_a_shared_code_stays_open_when_neither_is_far_ahead_or_there_is_too_little_to_go_on(tmp_path):
    a, b, c = shared_pair()
    assert index(tmp_path, [chan(a, "hashtag", 10), chan(b, "hashtag", 6)]).view()["likely"] == {}
    assert index(tmp_path, [chan(a, "hashtag", 3), chan(b, "hashtag", 0)]).view()["likely"] == {}
    assert index(tmp_path, [chan(a, "hashtag", 40, age=9 * 86400), chan(b, "hashtag", 2, age=9 * 86400)]).view()["likely"] == {}   # all older than a week


def test_the_page_uses_the_likely_name_and_names_what_it_cannot_place():
    from pathlib import Path
    page = (Path(__file__).resolve().parents[1] / "plugin" / "ui" / "index.html").read_text()
    assert "m.likely || {}" in page and "out[k] = [n]" in page
    assert "Unknown channel ${l.slice(5)}" in page and 'join(" or ")' in page


def test_channel_data_packets_are_named_the_same_way():
    from pathlib import Path
    page = (Path(__file__).resolve().parents[1] / "plugin" / "ui" / "index.html").read_text()
    assert "(r.type === 5 || r.type === 6) && payload.length >= 2" in page


def test_the_page_never_calls_window_open():
    """The page declares its own open() (it opens a panel), which replaces window.open: a call meant to open a tab
    would open a panel named after the address instead. New tabs are opened with a link."""
    import re
    from pathlib import Path
    page = (Path(__file__).resolve().parents[1] / "plugin" / "ui" / "index.html").read_text()
    code = re.sub(r"//[^\n]*", "", page)
    assert "function open(sel" in page and "window.open(" not in code
    assert 'a.target = "_blank"; a.rel = "noopener"; a.click();' in page
