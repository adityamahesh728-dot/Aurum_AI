"""Verify the deployed Vite shell and same-origin entry files."""

from html.parser import HTMLParser
from pathlib import Path
import re


class Entry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = False
        self.assets: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div" and a.get("id") == "root":
            self.root = True
        if tag == "script" and a.get("type") == "module":
            self.assets[a.get("src") or ""] = "js"
        if tag == "link" and a.get("rel") == "stylesheet":
            self.assets[a.get("href") or ""] = "css"


def entries(body: bytes) -> dict[str, str]:
    page = Entry()
    page.feed(body.decode("utf-8"))
    if not page.root or set(page.assets.values()) != {"js", "css"}:
        raise ValueError("Missing React shell")
    for path, kind in page.assets.items():
        if not re.fullmatch(r"/assets/[\w.-]+\." + kind, path):
            raise ValueError("Invalid asset path")
    return page.assets


def built(dist: Path) -> bool:
    try:
        for path in entries((dist / "index.html").read_bytes()):
            with (dist / path[1:]).open("rb") as f:
                if not f.read(128).strip():
                    return False
        return True
    except (OSError, ValueError):
        return False
