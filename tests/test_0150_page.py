# SPDX-License-Identifier: GPL-3.0-only
"""Found in acceptance testing of 0.15.0 on a real repeater: what the page lets in, and what it says."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from porchlight.core import HASHTAG_RE

PAGE = (Path(__file__).resolve().parents[1] / "plugin" / "ui" / "index.html").read_text()
node = pytest.mark.skipif(not shutil.which("node"), reason="needs node")


def js(expr):
    out = subprocess.run(["node", "-e", f"console.log(JSON.stringify({expr}))"], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@node
def test_a_channel_name_typed_in_is_held_to_the_rule_for_names_sent_on_air():
    """Names can't be taken back, so the page must refuse what the porch itself would call invalid."""
    rule = re.search(r"const TAG_OK = (/.+?/);", PAGE).group(1)
    names = ["#mytown", "#mytown-wx", "#a1", "#wx_2", "#name!", "#2", "#bad name", "#", "#-x", "#" + "a" * 31, "#" + "a" * 32, "#ünï"]
    got = js(f"{json.dumps(names)}.map(n => {rule}.test(n))")
    assert got == [bool(HASHTAG_RE.fullmatch(n)) for n in names]
    assert got[:4] == [True] * 4 and not any(got[4:9])
    # both ways in use it, and a bad name adds nothing
    assert PAGE.count("checkedTags(m.names)") == 2 and "Nothing was added." in PAGE


@node
def test_a_name_source_must_be_the_https_address_of_a_list():
    block = PAGE[PAGE.index('if (m.what === "addSource") {'):PAGE.index('if (m.what === "addPrivate"')]
    body = block[block.index("{") + 1:block.index("const cur = await readSettings()")]
    fn = f"(m) => {{ try {{ {body} return url; }} catch (e) {{ return 'ERR ' + e.message; }} }}"
    cases = ["not a url", "example", "http://example.com/names.txt", "https://example.com/page.html",
             "https://example.com/names.txt", "example.com/list/index.json", "https://example.com/n.txt.gz?v=2"]
    got = js(f"{json.dumps(cases)}.map(u => ({fn})({{url: u}}))")
    assert [g.startswith("ERR") for g in got] == [True, True, True, True, False, False, False]
    assert got[5] == "https://example.com/list/index.json"


def test_an_old_knock_is_history_and_a_knock_before_lighting_says_so():
    assert "if (Date.now() / 1000 - m.t < 300) splashTalk(m);" in PAGE
    dark, was_dark, waiting = (PAGE.index(t) for t in ("The porch is dark, so it stays quiet.",
                                                        "The porch was dark when this came in", "Waiting for the porch to answer"))
    assert dark < was_dark < waiting   # checked before it claims to be waiting for an answer


def test_a_dark_porch_does_not_list_the_steps_that_lit_it():
    # 0.15.6: nor does a lit one that is well; the steps show while lighting and when one of them failed
    assert "showSteps = busyNow || steps.some(x => !x.ok)" in PAGE


def test_a_removal_that_left_the_access_token_says_so():
    assert "press Remove again to take it away too" in PAGE


def test_on_a_phone_the_layer_bar_scrolls_and_the_timeline_chart_is_drawn():
    phone = PAGE[PAGE.index("@media (max-width:760px) {\n    :root"):PAGE.index("@media (prefers-reduced-motion")]
    assert "#layers .btn { flex:none; white-space:nowrap;" in phone and "#time .seg .btn { flex:1; white-space:nowrap; }" in phone
    # the timeline is part of the sheet there, so "tucked away" on a wide screen must not leave its chart blank
    assert '(AWAY.time && !matchMedia("(max-width:760px)").matches)' in PAGE


def test_coming_back_to_a_hidden_tab_does_not_play_back_what_was_missed():
    """Nothing is asked of openHop while the tab is hidden; on return the missed packets are history, not live."""
    poll = PAGE[PAGE.index("async function pollLive() {"):PAGE.index("setInterval(() => { if (!document.hidden) pollLive(); }")]
    assert "back = !first && Date.now() - livePolledAt > 20000" in poll
    skip = poll.index("if (first || (back && newest - r.timestamp > 8))")
    assert "continue;" in poll[skip:poll.index("\n", skip)] and skip < poll.index("handle(MM.build(")


def test_what_cannot_be_taken_back_is_asked_for_twice():
    """A name, an extra name, a name source and a region name are kept for good: each needs a second press."""
    adder = PAGE[PAGE.index("const adder = (ph, label, what, key, done) =>"):PAGE.index("const tags = n =>")]
    first = adder.index("if (sure !== val)")
    assert "It can't be taken back. Press Add again to confirm." in adder
    assert "return; }" in adder[first:adder.index("send(what", first)]      # the first press sends nothing
    assert "i.oninput = reset" in adder                                      # editing the box starts over
    regions = PAGE[PAGE.index('i.setAttribute("aria-label", "Region names to add")'):PAGE.index('rpc("addRegions", { names })')]
    assert "if (sh.sure !== val)" in regions and "A region name can't be taken back. Press Add again to confirm." in regions


@node
def test_the_page_calls_a_request_what_the_porch_answers_and_nothing_else():
    """Seen on a real repeater: "Sorry porchlight was pushing updates @[someone]" slid out as "Asked in #porchlight",
    waiting for an answer the porch rightly never gives. The page now applies the porch's own rules (speaker.py)."""
    import porchlight.speaker as sp
    def porch_says(text):   # the same order of tests as Speaker.hear()
        body = re.sub(r"^@\[porchlight\]\s*", "", text.strip(), flags=re.I)
        if sp.Speaker.looks_like_a_porch(body):
            return None
        low = body.lower()
        if sp.HELP_RE.match(low):
            return "help"
        if sp.KNOCK_RE.match(low):
            return "knock"
        k = next((k for k in sorted(sp.KNOCKS, key=len, reverse=True)
                  if low == k or low.startswith(k + " ") or re.match(re.escape(k) + r"[!?.]+$", low)), None)
        if k:
            return "help" if re.match(r"help\b", low[len(k):].strip()) else "knock"
        return "names" if [n for n in sp.Speaker.bare_names(body) if n != sp.CHANNEL] else None
    said = ["porchlight", "Porchlight", "porchlight!", "knock", "knock knock", "knock it off", "help", "!help", "/help", "porchlight help",
            "porchlight regions", "porchlight region in", "porch light", "#porchlight", "#mytown", "#mytown, #wx #echo", "#a #b #c #d",
            "@[Porchlight] porchlight", "Sorry porchlight was pushing updates @[Towtkguy18]", "is porchlight working?", "thanks!",
            "anyone on #wx tonight?", "@[Bo] Welcome! Active near here: #wx", "2/3 #echo 8", "#wx (heard for the first time near X)", "#2", ""]
    a, b = PAGE.index("const asksPorch = "), PAGE.index("const talkKind = ")
    got = js(f"(() => {{ {PAGE[a:b]} return {json.dumps(said)}.map(asksPorch); }})()")
    assert got == [porch_says(t) for t in said]
    assert got[said.index("Sorry porchlight was pushing updates @[Towtkguy18]")] is None and got[0] == "knock"
    # conversation gets a note, not the slide-out, and isn't counted as an ask
    assert 'if (kind === "chat") { note(' in PAGE and '["chat", "Said in #porchlight"]' in PAGE
    assert 'talkKind(m)[0] === "knock"' in PAGE
