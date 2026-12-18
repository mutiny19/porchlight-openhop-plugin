"""0.14.0, the last two suggestions from the openHop team's review of 0.13.0: better bot detection (no bot-to-bot loops)
and holding back when the mesh is congested."""
import time

import pytest

from porchlight import bots as bt
from porchlight import porch as pc
from test_0120 import make
from test_0140 import answered
from test_policy_transmissions import Companion


# ---- bot detection ----

@pytest.mark.parametrize("name", ["EchoBot", "Weather Bot", "wx-bot", "bot7", "BOT", "MeshBot 2", "ping bots",
                                  "\U0001F916 helper", "AQI_Bot"])
def test_a_name_that_says_bot_is_a_bot(name):
    assert bt.name_says_bot(name)


@pytest.mark.parametrize("name", ["Abbott", "Botany Bay", "Talbot", "robotics club", "Bob", "Visitor", "KM04", "Abbot"])
def test_people_whose_names_only_contain_the_letters_are_not(name):
    assert not bt.name_says_bot(name)


@pytest.mark.parametrize("text", ["ack @[Ann] 2 hops", "@[Ann] pong", "echo: hi", "SNR 5.25 RSSI -98", "snr=-3",
                                  "path 7bf6,c80b,1a2b", "via 7b>c8>1a"])
def test_machine_made_posts(text):
    assert bt.looks_machine_made(text)


@pytest.mark.parametrize("text", ["good morning all", "acknowledged, thanks!", "anyone near Fishers?", "#test",
                                  "my radio is a Heltec V3", "back in 5", "73 from the porch"])
def test_peoples_posts(text):
    assert not bt.looks_machine_made(text)


def view_with(sender, texts):
    now = time.time()
    return {"channels": [{"name": "#test", "kind": "hashtag",
                          "msgs": [{"t": now - 60 * i, "sender": sender, "text": t} for i, t in enumerate(texts)]}]}


def test_a_sender_whose_posts_are_mostly_machine_made_is_a_bot():
    b = bt.Bots(lambda: view_with("Relay7", ["ack @[A] 1 hop", "ack @[B] 3 hops", "SNR 4 RSSI -90", "hello"]))
    assert b.is_bot("relay7") and b.why("Relay7") == "posts"
    assert b.view()["spotted"] == [{"name": "Relay7", "why": "posts"}]


def test_a_person_who_sometimes_shares_a_signal_report_is_not():
    b = bt.Bots(lambda: view_with("Ann", ["SNR 4 here", "morning!", "anyone on?", "nice weather", "73"]))
    assert not b.is_bot("Ann")


def test_two_machine_posts_are_not_enough():
    b = bt.Bots(lambda: view_with("New", ["ack @[A] 1 hop", "pong"]))
    assert not b.is_bot("New")


def test_requests_fired_at_porchlight_posts_twice_mark_a_loop_for_a_day():
    b, t = bt.Bots(), time.time()
    assert not b.reflex("Relay7", t, t - 1.5)       # once could be chance
    assert not b.reflex("Ann", t, t - 30)           # a person reading and typing
    assert b.reflex("Relay7", t + 60, t + 58)       # twice within an hour: a loop
    assert b.is_bot("Relay7") and b.why("Relay7") == "loop"


def test_include_bot_traffic_leaves_the_owners_list_and_the_loop_guard():
    b, t = bt.Bots(lambda: view_with("Relay7", ["ack @[A] 1", "ack @[B] 2", "pong"])), time.time()
    b.configure({"detect_bots": False, "ignore_names": ["Weather Station"]})
    assert not b.is_bot("EchoBot") and not b.is_bot("Relay7") and b.is_bot("weather station")
    assert b.view() == {"detect": False, "spotted": []}
    b.reflex("Looper", t, t - 1)
    assert b.reflex("Looper", t + 9, t + 8) and b.is_bot("Looper")  # the loop guard is always on


def test_a_bot_named_bot_is_never_answered(tmp_path):
    s = make(tmp_path)
    assert not answered(s, "EchoBot", "porchlight") and not answered(s, "EchoBot", "help")
    assert answered(s, "Visitor", "porchlight")


def test_a_bot_that_answers_porchlight_posts_stops_getting_answers(tmp_path):
    s = make(tmp_path)
    for i, ask in enumerate(("porchlight", "help", "porchlight regions")):
        now = time.time()
        s.hear({"t": now - 1, "sender": "Porchlight", "text": "#x (heard for the first time near Elsewhere)", "hops": 1})
        got = answered(s, "Relay7", ask) if i == 0 else None
        if i == 0:
            assert got  # the first quick request is still answered: once could be chance
        else:
            s.hear({"t": time.time(), "sender": "Relay7", "text": ask, "hops": 1})
    assert s.bots.why("Relay7") == "loop"
    s.knocked.clear()
    assert not answered(s, "Relay7", "porchlight")


def rows_for(tmp_path, chans, **cfg):
    now = time.time()
    view = {"channels": [{"name": n, "kind": "hashtag", "msgs": [{"t": now - 60 * i, "sender": snd, "text": t}
                                                               for i, (snd, t) in enumerate(msgs)]}
                         for n, msgs in chans.items()]}
    s = make(tmp_path, top_count=3, **cfg)
    s.view_fn = s.bots.view_fn = lambda: view
    s.bots.learned_at = 0
    return {r[0]: r for r in s._rows()}, [r[0] for r in s._rows()]


PEOPLE = [(f"P{i}", "hi") for i in range(6)]


def test_a_channel_half_or_more_detected_bot_posts_is_listed_as_bots_after_the_busiest(tmp_path):
    rows, order = rows_for(tmp_path, {
        "#beeps": [("EchoBot", "pong")] * 20 + [("P1", "hi")] * 4,
        "#half": [("WxBot", "temp 41F")] * 3 + [("P1", "hi")] * 3,
        "#mostlypeople": [("WxBot", "temp 41F")] * 2 + [("P2", "hey")] * 3,
        "#people": PEOPLE})
    assert rows["#beeps"][3] and rows["#half"][3] and not rows["#mostlypeople"][3] and not rows["#people"][3]
    assert order.index("#people") < order.index("#beeps") and order.index("#mostlypeople") < order.index("#half")
    assert rows["#beeps"][1] == 24  # a guess never wipes out posts: they are counted, the channel is labelled


def test_the_owners_bot_names_still_do_not_count_at_all(tmp_path):
    rows, _ = rows_for(tmp_path, {"#wx": [("Weather Station", "41F")] * 9 + [("P1", "hi")] * 2},
                       ignore_names=["Weather Station"])
    assert rows["#wx"][1] == 2 and not rows["#wx"][3]


def test_include_bot_traffic_never_labels_a_channel(tmp_path):
    rows, _ = rows_for(tmp_path, {"#beeps": [("EchoBot", "pong")] * 20}, detect_bots=False)
    assert not rows["#beeps"][3] and rows["#beeps"][1] == 20


def test_the_knock_answer_marks_a_bot_heavy_channel(tmp_path):
    from test_porchlight import hear_all
    s = make(tmp_path, top_count=3)
    now = time.time()
    view = {"channels": [{"name": "#test", "kind": "hashtag", "msgs": [{"t": now - 60 * i, "sender": "EchoBot",
                                                                       "text": "pong"} for i in range(6)]},
                         {"name": "#people", "kind": "hashtag", "msgs": [{"t": now - 60 * i, "sender": f"P{i}",
                                                                         "text": "hi"} for i in range(3)]}]}
    s.view_fn = s.bots.view_fn = lambda: view
    s.mark_greeted("Regular")
    out = " ".join(hear_all(s, "Regular", "porchlight"))
    assert "#people 3" in out and "#test (bots)" in out


# ---- congestion ----

class Air(Companion):
    def __init__(self, heard=0, lbt=0):
        super().__init__()
        now = time.time()
        self.pkts = [{"timestamp": now - 5, "rssi": -100} for _ in range(heard)] + \
                    [{"timestamp": now - 30, "lbt_channel_busy": True} for _ in range(lbt)]

    def call(self, method, path, body=None, **q):
        if path == "/api/recent_packets":
            return self.pkts
        return super().call(method, path, body, **q)


def porch_with(tmp_path, api, **cfg):
    p = pc.Porch(tmp_path)
    p.configure({"max_posts_per_hour": 30, "settle_s": 0, "busy_wait_s": 0.2, **cfg}, api)
    p.s.update(lit=True, port=5060, area="Springfield, IL")
    p.check = lambda: p.lit
    return p


@pytest.mark.parametrize("heard,lbt,busy", [(2, 0, False), (11, 1, False), (12, 0, True), (0, 2, False), (2, 30, False), (17, 3, True)])
def test_busy_is_packets_heard_in_a_minute_not_busy_channel_transmissions(tmp_path, heard, lbt, busy):
    assert porch_with(tmp_path, Air(heard, lbt)).busy() is busy


def test_on_a_calm_mesh_a_post_goes_out_even_without_a_quiet_moment(tmp_path):
    p = porch_with(tmp_path, Air(heard=3))
    p.quiet_air = lambda *a, **k: False  # never quiet, but not crowded either: as before 0.14.0
    assert p.say("hello", quiet_s=5, max_s=0.1) and p.api.sent


def test_on_a_busy_mesh_a_post_that_never_finds_quiet_air_is_dropped(tmp_path):
    p = porch_with(tmp_path, Air(heard=20))
    p.quiet_air = lambda *a, **k: False
    assert not p.say("hello", quiet_s=5, max_s=0.1) and not p.api.sent


def test_on_a_busy_mesh_a_post_waits_for_quiet_then_goes(tmp_path):
    p = porch_with(tmp_path, Air(heard=20))
    tries = iter([False, True])
    p.quiet_air = lambda *a, **k: next(tries)
    assert p.say("hello", quiet_s=5, max_s=0.1) and p.api.sent


def test_the_page_sees_how_busy_the_mesh_is(tmp_path):
    p = porch_with(tmp_path, Air(heard=14))
    p.busy()
    assert p.view()["air"]["busy"] is True and p.view()["air"]["heard_1m"] == 14


def test_a_busy_mesh_gets_shorter_answers_and_no_announcements(tmp_path):
    s = make(tmp_path, max_parts_per_answer=4, announce=True)
    assert s.most_parts() == 4
    s.porch.busy = lambda: True
    assert s.most_parts() == 2
    claimed = []
    s._spawn = lambda fn, *a: claimed.append(a)
    s.consider_news()
    assert claimed == []
