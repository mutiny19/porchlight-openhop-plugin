# Copyright (C) 2026 HOOP and Porchlight contributors. GPL-3.0-only; keep this line and the credit in NOTICE.
# Porchlight (GPL-3.0-only), a community project: https://github.com/mutiny19/porchlight-openhop-plugin
"""What the page's map needs that openHop can't tell it: which channel each post belongs to, and whether a person or a
bot sent it.

openHop already has the rest (repeaters and where they are, each packet's path, the live packets), and the page reads
those from openHop itself with the owner's sign-in. This module reads channel packets through openHop's API with the
plugin's own token, as Porchlight's watcher does, decodes them with the keys of the hashtag channels this plugin knows,
and keeps one small record per post: when, which channel, a number standing for the sender, bot or not, and the
repeaters it came through. No text and no names. The watcher puts it in runtime.json for the page.

It never transmits, opens no port and reads no database. Nothing here is used when the porch speaks."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time

from .core import PUBLIC_SECRET, decrypt, hashtag_secret

log = logging.getLogger("porchlight")

DAYS = 31


def path_of(rec: dict) -> list[str]:
    """The repeaters a packet came through, sender's side first."""
    if rec.get("route") in (0, 1) and rec.get("original_path"):
        try:
            return [str(h) for h in json.loads(rec["original_path"])]
        except (ValueError, TypeError):
            return []
    return [str(rec["upstream_hash"])] if rec.get("upstream_hash") else []


class Index:
    def __init__(self, data_dir):
        self.dir = str(data_dir)
        self.porch = {"mtime": None, "msgs": [], "bots": {"porchlight"}, "kept": {}, "hashes": {}, "likely": {}, "ph": [], "first": {}}
        # packet hash -> (t, channel, sender, path): never the text
        self.posts = {"by_hash": {}, "cursor": None, "sig": None, "at": 0.0, "oldest": None}
        self.lock = threading.Lock()
        self.cap = 100   # posts kept per channel for the page (the watcher's own per_channel setting)
        self._view, self._view_key = None, None

    # ---- this plugin's own saved data (read only) -------------------------------------------------------------
    def load_porch(self) -> bool:
        """Hashtag messages the watcher saved: (t, channel, sender, path). Re-read when the file changes."""
        f = os.path.join(self.dir, "state.json")
        try:
            mtime = os.path.getmtime(f)
        except OSError:
            return False
        if mtime == self.porch["mtime"]:
            return True
        try:
            with open(f) as fh:
                s = json.load(fh)
        except (OSError, ValueError):
            return False
        bots = set()
        try:
            with open(os.path.join(self.dir, "config.json")) as fh:
                cfg = json.load(fh)
            bots = {str(n).strip().lower() for n in (cfg.get("ignore_names") or [])}
            self.cap = max(20, min(500, int(cfg.get("per_channel") or 100)))
        except (OSError, ValueError, TypeError):
            pass
        try:   # bots the porch spotted by itself (its "Attempt to exclude bot traffic" choice) count as bots here too
            with open(os.path.join(self.dir, "runtime.json")) as fh:
                spotted = (json.load(fh).get("bots") or {}).get("spotted") or []
            bots |= {str(b.get("name") or "").strip().lower() for b in spotted if isinstance(b, dict)} - {""}
        except (OSError, ValueError, AttributeError):
            pass
        ch = s.get("channels") or {}
        items = [c for c in (ch.values() if isinstance(ch, dict) else ch) if c.get("kind") in ("hashtag", "discovered")]
        msgs, kept, hashes, ph, first, recent, week = [], {}, {}, [], {}, {}, time.time() - 7 * 86400
        # The Public channel is read too, and its packets pass this repeater like any other: give its code its name, so
        # the map does not call a post on Public an unknown channel. Its posts are still not in the index.
        for c in (ch.values() if isinstance(ch, dict) else ch):
            if c.get("kind") == "public":
                pub = hashlib.sha256(bytes.fromhex(PUBLIC_SECRET)).hexdigest()[:2].upper()
                hashes.setdefault(pub, set()).add(c.get("name") or "Public")
                recent[c.get("name") or "Public"] = sum(1 for m in c.get("msgs") or [] if (m.get("t") or 0) >= week)
        for c in items:
            name = c.get("name") or c.get("key")
            if c.get("first"):
                first[name] = c["first"]
            ts = [m.get("t") or 0 for m in c.get("msgs") or []]
            if ts:   # the watcher keeps the last 100 of each channel: a full channel has nothing older than its oldest
                kept[name] = (min(ts), len(ts) >= 100)
            for m in c.get("msgs") or []:
                try:
                    path = (json.loads(m["path"]) if isinstance(m.get("path"), str) else m.get("path")) or []
                except ValueError:
                    path = []
                msgs.append((m.get("t") or 0, name, (m.get("sender") or "").strip(), [str(h) for h in path]))
                ph.append(m.get("ph"))
            if str(name or "").startswith("#"):   # the hash byte its packets carry, so packets get names
                h = hashlib.sha256(hashlib.sha256(str(name).encode()).digest()[:16]).hexdigest()[:2].upper()
                hashes.setdefault(h, set()).add(name)
                recent[name] = sum(1 for t in ts if t >= week)
        # A code is one byte, so two channels can share it. Where one of them has nearly all the posts of the last week
        # (9 in 10, and at least 5), a passing packet with that code is most likely that one: the map names it so.
        likely = {}
        for h, v in hashes.items():
            if len(v) > 1:
                n = sorted(((recent.get(x, 0), x) for x in v), reverse=True)
                total = sum(k for k, _ in n)
                if total >= 5 and n[0][0] * 10 >= total * 9:
                    likely[h] = n[0][1]
        self.porch = {"mtime": mtime, "msgs": msgs, "bots": bots | {"porchlight"}, "kept": kept, "ph": ph, "first": first,
                      "hashes": {h: sorted(v) for h, v in hashes.items()}, "likely": likely}
        return True

    # ---- channel posts from openHop's packet log, through its API -----------------------------------------------
    def add(self, recs) -> bool:
        """Decode channel packets (openHop's /api/filtered_packets records) with the keys of the channels known, and
        keep one record each. A packet already kept is skipped. True if anything was added."""
        with self.lock:
            return self._add(recs)

    def _add(self, recs) -> bool:
        P, hashes = self.posts, self.porch["hashes"]
        before = len(P["by_hash"])
        for rec in recs:
            ts = rec.get("timestamp") or 0
            if ts and (P["oldest"] is None or ts < P["oldest"]):
                P["oldest"] = ts
            P["cursor"] = max(P["cursor"] or 0, ts)
            payload = rec.get("payload") or ""
            if rec.get("is_duplicate") or not rec.get("rssi") or len(payload) < 4:
                continue   # a repeat of one already counted, or this repeater's own transmission
            key = rec.get("packet_hash") or f"id{rec.get('id')}"
            if key in P["by_hash"]:
                continue
            try:
                raw = bytes.fromhex(payload)
            except ValueError:
                continue
            for name in hashes.get(payload[:2].upper(), ()):
                got = decrypt(hashtag_secret(name), raw)
                if got:
                    sender = got[1].split(": ", 1)[0].strip() if ": " in got[1] else ""
                    P["by_hash"][key] = (ts, name, sender, path_of(rec))
                    break
        if len(P["by_hash"]) > 20000:
            cut = time.time() - (DAYS + 9) * 86400
            P["by_hash"] = {k: v for k, v in P["by_hash"].items() if v[0] > cut}
        return len(P["by_hash"]) != before

    def update(self, fetch_since, every: float = 15.0, catch_up: bool = True) -> bool:
        """Read openHop's packet log (at most every `every` seconds). fetch_since(start) returns its
        /api/filtered_packets records for channel packets since `start`. The first time, and again whenever the
        channels known change, it reads about a month, so posts heard before a channel was discovered get their name
        too. After that it reads only what is new; with catch_up False it reads nothing more, for a caller that is
        handed new records as they are fetched (add). True if anything changed."""
        self.load_porch()
        with self.lock:
            P = self.posts
            if time.time() - P["at"] < every:
                return False
            P["at"] = time.time()
            sig = tuple(sorted((h, tuple(v)) for h, v in self.porch["hashes"].items()))
            fresh = sig != P["sig"]
            if fresh:
                P.update(by_hash={}, cursor=None, sig=sig, oldest=None)
            elif not catch_up:
                return False
            start = P["cursor"] - 60 if P["cursor"] else time.time() - DAYS * 86400
            changed = self._add(fetch_since(start))
            if P["cursor"] is None:
                P["cursor"] = time.time()
            return changed

    def all_posts(self) -> list:
        """Every hashtag post known: decoded from the packet log, plus the saved posts the log no longer holds (the
        same packet is counted once). (t, channel, sender, path)."""
        got = self.posts["by_hash"]
        out = list(got.values())
        oldest = self.posts["oldest"] or 0
        for (t, name, sender, path), ph in zip(self.porch["msgs"], self.porch["ph"]):
            if got and ((ph and ph in got) or (not ph and t >= oldest)):
                continue
            out.append((t, name, sender, path))
        return out

    def view(self) -> dict:
        """The index for the page, small and bounded: it does not grow with how busy the mesh is.
        posts: the newest `cap` posts of each channel (100, the watcher's per_channel), as [when, channel number,
        sender number, 1 if a bot or a porch, path number], oldest first; paths: each way in once, as "hop,hop,…".
        These place things on the map. hours: posts by people per channel per hour for four weeks, so totals and the
        weekly rhythm stay right for a channel with far more than `cap` posts. No text and no names."""
        self.load_porch()
        now = time.time()
        key = (self.porch["mtime"], len(self.posts["by_hash"]), self.posts["cursor"], int(now // 3600), self.cap)
        if key == self._view_key and self._view is not None:
            return self._view
        posts, bots = sorted(self.all_posts(), key=lambda p: p[0]), self.porch["bots"]
        start, by_hour, per = (int(now) // 3600 - 28 * 24 + 1) * 3600, {}, {}
        for t, name, sender, path in posts:
            per.setdefault(name, []).append((t, name, sender, path))
            if t >= start and sender.lower() not in bots:
                h = by_hour.setdefault(name, {})
                k = int((t - start) // 3600)
                h[k] = h.get(k, 0) + 1
        trimmed = {name for name, rows in per.items() if len(rows) > self.cap}
        keep = sorted((p for rows in per.values() for p in rows[-self.cap:]), key=lambda p: p[0])
        chans, senders, paths, rows = {}, {}, {}, []
        for t, name, sender, path in keep:
            s = sender.lower()
            rows.append([int(t), chans.setdefault(name, len(chans)), senders.setdefault(s, len(senders)),
                         1 if s in bots else 0, paths.setdefault(",".join(path), len(paths))])
        names = set(chans) | set(self.porch["first"]) | {n for v in self.porch["hashes"].values() for n in v}
        first = dict(self.porch["first"])
        for name, rs in per.items():   # when each channel was first heard, even where the posts themselves are no longer listed
            if rs and (name not in first or rs[0][0] < first[name]):
                first[name] = rs[0][0]
        self._view = {"v": 3, "cap": self.cap, "chans": list(chans), "paths": list(paths), "posts": rows,
                      # how far back the listed posts of each channel reach, and whether older ones were left out
                      "kept": {name: [rs[-self.cap:][0][0], name in trimmed] for name, rs in per.items() if rs},
                      "log_from": None if trimmed else (self.posts["oldest"] if self.posts["by_hash"] else None),
                      "hours": {"start": start, "by": {n: sorted(h.items()) for n, h in by_hour.items()}},
                      "first": first, "hashes": self.porch["hashes"], "likely": self.porch.get("likely", {}),
                      # each hashtag channel's secret, which anyone can work out from its name: for the "join this
                      # channel" link and QR code (meshcore://channel/add, the MeshCore app's format)
                      "secrets": {n: hashtag_secret(n).hex() for n in names if str(n).startswith("#")}}
        self._view_key = key
        return self._view


class Feed:
    """Keeps the index beside the watcher, on its own thread so a month of history never holds up the porch.
    The watcher hands over each batch of records it fetches (heard), so no packet is asked of openHop twice; only the
    first read, and a read after a channel's name is found, go back a month."""

    def __init__(self, watcher):
        self.w = watcher
        self.index = Index(watcher.data)
        self.error = "Starts once Porchlight is connected to openHop"
        self._regions_done: set = set()
        self._neighbours_at = 0.0

    def view(self) -> dict:
        try:
            return {**self.index.view(), "error": self.error}
        except Exception as e:   # the map is extra: never stop the page's data over it
            return {"v": 3, "chans": [], "paths": [], "posts": [], "error": str(e)[:200]}

    def heard(self, recs) -> None:
        """Records the watcher just fetched for itself."""
        try:
            if self.index.posts["sig"] is not None and self.index.add(recs):
                self.w.store.dirty = True
        except Exception as e:
            log.warning("map index: %s", e)

    def learn_regions(self) -> None:
        """Region names the owner added on the page (the `regions_added` setting): learned the way a name sent on air
        is, tested against the tagged messages kept here and remembered. Nothing is transmitted."""
        for name in self.w.cfg.get("regions_added") or []:
            if isinstance(name, str) and name not in self._regions_done:
                self._regions_done.add(name)
                got = self.w.regions.suggest(name)
                if got and got["result"] in ("matched", "noted"):
                    log.info("region added by the owner: %s %s", got["name"], got["result"])
                    self.w.store.dirty = True

    def learn_from_neighbours(self, every: float = 600.0) -> None:
        """Region names this repeater's direct neighbours say they carry. openHop asks them itself (MeshCore's
        anon-regions request) and keeps the answers; this only reads them (/api/neighbor_scopes), at most every ten
        minutes, and remembers the names as names to try, the way a name sent on air is. It changes nothing in what
        this repeater carries, and transmits nothing. An openHop without that feature is simply skipped."""
        api = self.w.porch.api
        if not api or time.time() - self._neighbours_at < every:
            return
        self._neighbours_at = time.time()
        rows = api.call("GET", "/api/neighbor_scopes")
        names = []
        for row in (rows.values() if isinstance(rows, dict) else []):
            if isinstance(row, dict):
                names += [n.strip() for n in str(row.get("scopes") or "").split(",") if n.strip()]
        for name in list(dict.fromkeys(names))[:100]:
            if name not in self._regions_done:
                self._regions_done.add(name)
                got = self.w.regions.suggest(name)
                if got and got["result"] in ("matched", "noted"):
                    log.info("region carried by a neighbour: %s %s", got["name"], got["result"])
                    self.w.store.dirty = True

    def run(self) -> None:
        while self.w.running:
            for step in (self.learn_regions, self.learn_from_neighbours):
                try:
                    step()
                except Exception as e:
                    log.warning("%s: %s", step.__name__, e)
            try:
                if self.w._token():
                    if self.index.update(self.w.fetch_since, catch_up=False) or self.error:
                        self.w.store.dirty = True
                    self.error = None
            except Exception as e:
                if self.error != str(e)[:200]:
                    self.error = str(e)[:200]
                    self.w.store.dirty = True
                    log.warning("map index: %s", e)
            for _ in range(50):
                if not self.w.running:
                    return
                time.sleep(0.1)
