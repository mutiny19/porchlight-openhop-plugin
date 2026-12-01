"""Regression tests for the third catalogue review (openhop-plugin-catalogue PR #58, on 0.11.2): a removal failure the
page recorded with the owner's sign-in must survive Connect again and hold back the backend's retry. The backend
and the page run together here: the backend in Python, the page's token-lifecycle block in node, each fed the
other's real output. No radio, no openHop, no network."""

from __future__ import annotations

import time

import pytest

from porchlight import porch as pc

from test_review_fixes import FakeApi
from test_ui_tokens import NODE, REFUSED, run

needs_node = pytest.mark.skipif(not NODE, reason="node not installed")


class Host(FakeApi):
    """openHop as it really is: deleting a companion it doesn't list is an error and saves nothing; uptime tells when
    it last restarted."""

    def __init__(self, uptime=1e6, **k):
        super().__init__(**k)
        self.uptime = uptime

    def call(self, method, path, body=None, **q):
        if path == "/api/stats":
            return {"uptime_seconds": self.uptime}
        if path == "/api/delete_identity" and not self.companions:
            self.calls.append((method, path))
            raise pc.PorchError("Companion 'porchlight' not found")
        return super().call(method, path, body, **q)


def backend_remove(tmp_path, settings, host, request="r2"):
    """The backend handling Remove with the settings the page saved, as the page then reads it."""
    p = pc.Porch(tmp_path)
    p.configure(settings, host)
    p.remove()
    p.s["done_request"] = request
    return p.view()


# ---- the backend alone ----

def test_the_backend_honours_a_failure_the_page_recorded(tmp_path):
    settings = {"api_token": "tok100", "api_token_id": 100, "remove_failed": {"at": time.time() - 60, "error": "x"}}
    view = backend_remove(tmp_path, settings, Host(companions=[]))  # list empty in memory, no restart since
    step = view["steps"][0]
    assert not step["ok"] and "nothing to remove" not in step["text"]
    assert view["remove_pending"]  # now the backend's failure too


def test_the_backend_clears_the_pages_failure_only_after_openhop_restarted(tmp_path):
    failed_at = time.time() - 600
    settings = {"api_token": "tok100", "api_token_id": 100, "remove_failed": {"at": failed_at, "error": "x"}}
    view = backend_remove(tmp_path, settings, Host(companions=[], uptime=20))
    assert view["steps"][0]["ok"] and "restarted" in view["steps"][0]["text"]
    assert view["remove_cleared_at"] >= failed_at


def test_a_page_failure_already_confirmed_is_not_pending(tmp_path):
    now = time.time()
    settings = {"remove_failed": {"at": now - 600, "error": "x"}, "remove_confirmed_at": now - 60}
    view = backend_remove(tmp_path, settings, Host(companions=[]))
    assert view["steps"][0]["ok"] and "nothing to remove" in view["steps"][0]["text"]


def test_a_successful_delete_clears_the_pages_failure(tmp_path):
    failed_at = time.time() - 60
    settings = {"remove_failed": {"at": failed_at, "error": "x"}}
    view = backend_remove(tmp_path, settings, Host(companions=[pc.IDENTITY]))
    assert view["steps"][0]["ok"] and view["remove_cleared_at"] >= failed_at


# ---- the reviewer's sequence, page and backend together ----

@needs_node
def test_failed_dashboard_removal_then_connect_again_then_backend_retry(tmp_path):
    # 1-2. Porchlight's token is refused, the page deletes with the owner's sign-in, openHop drops the companion from
    #      its list in memory but fails to save its config.
    r = run(run="remove", requestId="r1", porch=REFUSED, settings={"api_token": "tok7", "api_token_id": 7}, tokens=[],
            companion=True, companionDropped=True)
    assert r["error"] and r["settings"]["remove_failed"] and r["companion"] is False
    # 3. Connect again: a new working token, the failure kept.
    r = run(run="connect", settings=r["settings"], tokens=[])
    settings = r["settings"]
    assert settings["api_token_id"] == 100 and settings["remove_failed"]
    # 4. Remove again: the backend now has a working token but openHop's list is empty and it hasn't restarted.
    host = Host(companions=[])
    view = backend_remove(tmp_path, settings, host)
    r = run(run="remove", requestId="r2", porch=view, settings=settings, tokens=[100], companion=False,
            strictDelete=True, uptime=1e6)
    assert r["error"] and not r["note"].startswith("Removed")
    assert r["settings"]["api_token_id"] == 100 and 100 in r["tokens"]  # credentials kept for the retry
    assert r["settings"]["remove_failed"]
    # 5. openHop restarts and reloads its saved config without the companion: now it's really gone.
    host.uptime = 0  # restarted just now, after both failures above
    view = backend_remove(tmp_path, r["settings"], host, request="r3")
    r = run(run="remove", requestId="r3", porch=view, settings=r["settings"], tokens=[100], companion=False,
            strictDelete=True, uptime=0)
    assert r["error"] is None and r["note"].startswith("Removed")
    assert r["settings"]["remove_failed"] is None and r["settings"]["api_token_id"] is None and r["tokens"] == []


@needs_node
def test_the_page_checks_for_itself_when_the_backend_does_not_say_it_covered_the_failure():
    # An older backend (or one that read the settings before the failure) reports success without remove_cleared_at.
    done = {"done_request": "r1", "steps": [{"text": "No companion 'Porchlight' in openHop: nothing to remove", "ok": True}]}
    settings = {"api_token": "tok100", "api_token_id": 100, "remove_failed": {"at": time.time() - 60, "error": "x"}}
    r = run(run="remove", requestId="r1", porch=done, settings=settings, tokens=[100], companion=False,
            strictDelete=True, uptime=1e6)
    assert r["error"] and "restart openHop" in r["error"]
    assert r["settings"]["api_token_id"] == 100 and r["settings"]["remove_failed"]
