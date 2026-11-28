#!/usr/bin/env python3
"""Runet Rising — optional REST API server (EXTENSION)

The website works as a purely static site (Live Server, python -m http.server,
etc.) fetching its JSON files directly. This OPTIONAL server upgrades the
same site with real REST endpoints, satisfying the coursework extension
"accessing JSON data via a REST API server":

    GET  /api/health                              -> {"ok": true}
    GET  /api/site                                -> data/site.json
    GET  /api/chapters                            -> list of chapter slugs
    GET  /api/chapters/<slug>                     -> data/<slug>.json
    GET  /api/chapters/<slug>/contributions       -> visitor events (JSON)
    POST /api/chapters/<slug>/contributions       -> add a visitor event

Visitor contributions are validated server-side (same rules as the
client's js/validator.js) and persisted to data/contributions.json.

Standard library only — no frameworks, no pip installs.

Run it:
    python3 api-server.py            # serves everything on http://localhost:8000
"""

import json
import os
import re
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
CONTRIB_FILE = os.path.join(DATA_DIR, "contributions.json")
PORT = 8000

CHAPTER_SLUG_RE = re.compile(r"^[a-z-]+$")
YEAR_RE = re.compile(r"^\d{4}s?$")


def load_json(path, fallback):
    """Read a JSON file, returning `fallback` if it is missing or broken."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return fallback


def validate_contribution(item):
    """Server-side mirror of the client validator's event schema."""
    errors = []
    if not isinstance(item.get("year"), str) or not YEAR_RE.match(item["year"]):
        errors.append("year must look like 1995 or 2020s")
    if not isinstance(item.get("title"), str) or not (3 <= len(item["title"]) <= 120):
        errors.append("title must be 3-120 characters")
    if not isinstance(item.get("description"), str) or not (10 <= len(item["description"]) <= 600):
        errors.append("description must be 10-600 characters")
    return errors


class RunetHandler(SimpleHTTPRequestHandler):
    """Static file server with REST endpoints under /api/."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    # -- helpers ----------------------------------------------------------
    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        # Permissive CORS so the page works from any local port too.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self):  # preflight
        self.send_response(204)
        self.end_headers()

    # -- routing ----------------------------------------------------------
    def do_GET(self):
        parts = [p for p in self.path.split("?")[0].split("/") if p]

        if parts == ["api", "health"]:
            return self.send_json({"ok": True, "server": "runet-rising-api"})

        if parts == ["api", "site"]:
            return self.send_json(load_json(os.path.join(DATA_DIR, "site.json"), {}))

        if parts == ["api", "chapters"]:
            slugs = sorted(
                f[:-5] for f in os.listdir(DATA_DIR)
                if f.endswith(".json") and f not in ("site.json", "contributions.json")
            )
            return self.send_json({"chapters": slugs})

        if len(parts) == 3 and parts[:2] == ["api", "chapters"]:
            slug = parts[2]
            if not CHAPTER_SLUG_RE.match(slug):
                return self.send_json({"error": "invalid chapter slug"}, 400)
            path = os.path.join(DATA_DIR, slug + ".json")
            if not os.path.isfile(path):
                return self.send_json({"error": "unknown chapter"}, 404)
            return self.send_json(load_json(path, {}))

        if len(parts) == 4 and parts[:2] == ["api", "chapters"] and parts[3] == "contributions":
            store = load_json(CONTRIB_FILE, {})
            return self.send_json(store.get(parts[2], []))

        if parts and parts[0] == "api":
            return self.send_json({"error": "not found"}, 404)

        return super().do_GET()  # static files (html, css, js, images, data)

    def do_POST(self):
        parts = [p for p in self.path.split("?")[0].split("/") if p]

        if len(parts) == 4 and parts[:2] == ["api", "chapters"] and parts[3] == "contributions":
            slug = parts[2]
            if not CHAPTER_SLUG_RE.match(slug):
                return self.send_json({"error": "invalid chapter slug"}, 400)

            length = int(self.headers.get("Content-Length", 0) or 0)
            try:
                item = json.loads(self.rfile.read(length).decode("utf-8"))
            except ValueError:
                return self.send_json({"error": "body must be JSON"}, 400)

            errors = validate_contribution(item)
            if errors:
                return self.send_json({"error": "validation failed", "details": errors}, 422)

            item = {
                "id": item.get("id"),
                "year": item["year"].strip(),
                "title": item["title"].strip(),
                "description": item["description"].strip(),
                "added": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            store = load_json(CONTRIB_FILE, {})
            store.setdefault(slug, []).append(item)
            with open(CONTRIB_FILE, "w", encoding="utf-8") as fh:
                json.dump(store, fh, ensure_ascii=False, indent=2)
            return self.send_json({"ok": True, "contribution": item}, 201)

        return self.send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    print(f"Runet Rising API + static site on http://localhost:{PORT}")
    print("Endpoints: /api/health /api/site /api/chapters /api/chapters/<slug>[/contributions]")
    ThreadingHTTPServer(("0.0.0.0", PORT), RunetHandler).serve_forever()
