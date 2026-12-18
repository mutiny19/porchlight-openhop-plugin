"""0.14.0: the openHop team's suggestions from the 0.13.0 catalogue review (openhop-plugin-catalogue#81):
answer only intentional requests; one answer per name or region submission when several porches hear it; a limit
on answers to any one sender, of every kind together, so a person or a bot can't use up the hourly budget and two
automated systems can never keep each other going."""
import threading
import time

import pytest

from test_porchlight import hear, hear_all
from test_0120 import make


# ---- explicit requests only: chat that mentions regions or scopes is conversation, not a request ----

@pytest.mark.parametrize("text", ["I set my scope yesterday", "what regions are you all in?", "scopes are confusing",
                                  "anyone using region scopes here", "Regions", "scope?"])
def test_a_mention_of_regions_or_scopes_gets_no_answer(tmp_path, text):
    s = make(tmp_path)
    assert hear(s, "Chatty", text) == []


@pytest.mark.parametrize("text", ["porchlight regions", "porchlight scopes", "Porchlight regions?", "porchlight region"])
def test_asking_porchlight_for_regions_is_still_answered(tmp_path, text):
    s = make(tmp_path)
    out = hear(s, "Asker", text)
    assert out and out[0].startswith("@[Asker] ")


@pytest.mark.parametrize("text", ["porchlight is cool", "is #test busy today?", "try #test and #wx and #echo and #a"])
def test_other_chat_gets_no_answer(tmp_path, text):
    s = make(tmp_path)
    assert hear(s, "Chatty", text) == []


# ---- one answer per submission: the other porches hear it and stay quiet ----

def slow(tmp_path, **cfg):
    """A porch that waits 0.4 s per hop, so another porch's answer can arrive first."""
    return make(tmp_path, reply_hop_seconds=0.4, **cfg)


def another_porch_answers(s, text, after=0.2):
    def go():
        time.sleep(after)
        s.hear({"t": time.time(), "sender": "Porchlight", "text": text, "hops": 1})
    threading.Thread(target=go, daemon=True).start()


def heard_here(s):
    s.store.submit = lambda n, now: {"name": n, "result": "named", "total": 12}


def test_a_porch_that_heard_the_channel_stays_quiet_when_a_nearer_one_answered(tmp_path):
    s = slow(tmp_path)
    heard_here(s)
    another_porch_answers(s, "@[Visitor] #tornadowatch added to Porchlight Elsewhere, 30 msgs here")
    hear(s, "Visitor", "#tornadowatch", hops=2)
    time.sleep(1.2)
    assert s.porch.said == []


def test_with_no_other_porch_it_still_answers_names(tmp_path):
    s = slow(tmp_path)
    heard_here(s)
    hear(s, "Visitor", "#tornadowatch", hops=1)
    time.sleep(0.8)
    assert s.porch.said and s.porch.said[0].startswith("@[Visitor] #tornadowatch added to")


def test_the_nearest_confirms_names_nobody_heard_only_when_no_porch_answered(tmp_path):
    s = slow(tmp_path)
    another_porch_answers(s, "@[Visitor] Added to Porchlight Elsewhere: #a, #b")
    hear(s, "Visitor", "#aaa #bbb", hops=1)
    time.sleep(1.0)
    assert s.porch.said == []


class Regions:
    def suggest(self, name, now):
        return {"name": name, "result": "known", "count": 9}


def test_one_answer_per_region_suggestion(tmp_path):
    s = slow(tmp_path)
    s.regions = Regions()
    another_porch_answers(s, "@[Visitor] Region in-ind: 40 scoped packets heard here in 72h")
    hear(s, "Visitor", "porchlight region in-ind", hops=2)
    time.sleep(1.2)
    assert s.porch.said == []


def test_a_region_suggestion_is_answered_when_no_other_porch_does(tmp_path):
    s = slow(tmp_path)
    s.regions = Regions()
    hear(s, "Visitor", "porchlight region in-ind", hops=1)
    time.sleep(0.8)
    assert s.porch.said and "Region in-ind: 9 scoped packets" in s.porch.said[0]


# ---- answers to any one sender, of every kind together ----

def answered(s, sender, text):
    return bool(hear_all(s, sender, text))


def test_one_sender_gets_3_answers_in_10_minutes_across_every_kind(tmp_path):
    s = make(tmp_path)
    assert answered(s, "Busy", "help")
    assert answered(s, "Busy", "porchlight")
    assert answered(s, "Busy", "porchlight regions")
    assert not answered(s, "Busy", "#tornadowatch")      # the 4th ask, a different kind, waits
    assert "#tornadowatch" in s.store.submitted              # but the name is still learned
    assert answered(s, "Someone else", "porchlight")      # other people aren't affected


def test_the_limit_frees_up_after_10_minutes(tmp_path):
    s = make(tmp_path)
    for text in ("help", "porchlight", "porchlight regions"):
        assert answered(s, "Busy", text)
    s.asked["busy"] = [t - 601 for t in s.asked["busy"]]
    s.knocked.clear()
    assert answered(s, "Busy", "porchlight")


def test_one_sender_gets_6_answers_an_hour(tmp_path):
    s = make(tmp_path)
    s.asked["busy"] = [time.time() - 3000 + i for i in range(6)]   # 6 answers earlier this hour, none in 10 min
    assert not answered(s, "Busy", "porchlight")
    s.asked["busy"] = [time.time() - 3000 + i for i in range(5)]
    s.knocked.clear()
    assert answered(s, "Busy", "porchlight")


def test_a_bot_that_keeps_asking_gets_at_most_3_answers(tmp_path):
    # two automated systems can never keep each other going: whatever another bot sends, and however it varies it,
    # it gets 3 answers in 10 minutes and 6 an hour, then nothing
    s = make(tmp_path)
    asks = ["porchlight", "help", "porchlight regions", "knock", "porchlight 1 of 2", "#a1", "#b2", "porchlight scopes",
            "knock knock", "#c3 #d4"]
    got = sum(answered(s, "Relay7", a) for a in asks)  # automation no detection rule spots (bots.py)
    assert got == 3


@pytest.mark.parametrize("per10,hour", [(0, 0), (99, 99), ("x", None)])
def test_the_limits_are_held_to_their_bounds(tmp_path, per10, hour):
    s = make(tmp_path, person_per_10min=per10, person_per_hour=hour)
    assert 1 <= s.n("person_per_10min") <= 6 and 1 <= s.n("person_per_hour") <= 12
