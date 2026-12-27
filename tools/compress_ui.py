#!/usr/bin/env python3
# Copyright (C) 2026 HOOP and Porchlight contributors. GPL-3.0-only; keep this line and the credit in NOTICE.
# Porchlight (GPL-3.0-only), a community project: https://github.com/mutiny19/porchlight-openhop-plugin
"""Write a gzip copy beside each of the page's files (plugin/ui). openHop serves the .gz copy to browsers that accept
it, so the repeater sends about a quarter of the bytes and compresses nothing itself. Run after changing the page;
tests/test_packaging.py fails if a copy no longer matches its file."""
import gzip
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "plugin" / "ui"
FILES = ["index.html", "assets/maplibre-gl.js", "assets/maplibre-gl.css"]


def main() -> None:
    for name in FILES:
        src = UI / name
        out = src.with_name(src.name + ".gz")
        data = gzip.compress(src.read_bytes(), compresslevel=9, mtime=0)   # no timestamp inside: the same bytes every time
        if not out.exists() or out.read_bytes() != data:
            out.write_bytes(data)
        print(f"{name}: {src.stat().st_size // 1024} KB -> {len(data) // 1024} KB")


if __name__ == "__main__":
    main()
