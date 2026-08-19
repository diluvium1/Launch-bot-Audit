"""Local SaaS shell. Same engine as the skill and the service kit. Not multi-tenant."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.jobs import save as save_job  # noqa: E402
from engine.jobs import validate as validate_job  # noqa: E402
from engine.report import render_client, render_technical  # noqa: E402
from engine.scan import scan_tree  # noqa: E402
from engine.store import record  # noqa: E402

STORE = ROOT / ".lba" / "findings.jsonl"
JOBS = ROOT / ".lba" / "jobs.jsonl"
DEFAULT_WORK = ROOT / "fixtures" / "shipped-fast"
PLANS = {
    "skill": {"price": "$39 one-time", "repos": 1, "cadence": "on-demand"},
    "starter": {"price": "$49/mo", "repos": 1, "cadence": "weekly"},
    "studio": {"price": "$199/mo", "repos": 5, "cadence": "weekly"},
    "service-audit": {"price": "$790", "repos": 1, "cadence": "once"},
    "service-harden": {"price": "$1,900", "repos": 1, "cadence": "once + patch"},
}


def run_scan(work: Path):
    result = scan_tree(work, target=work.name, branch="local")
    try:
        record(result, STORE)
    except OSError:
        pass
    return result


def payment_link() -> str:
    return (os.environ.get("STRIPE_PAYMENT_LINK_AUDIT") or "").strip()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _html(self, body: str, status: int = 200):
        payload = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _text(self, body: str, ctype: str = "text/markdown; charset=utf-8", status: int = 200):
        payload = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _file(self, path: Path, ctype: str):
        if not path.exists():
            self._html("<h1>Not found</h1>", 404)
            return
        self._text(path.read_text(encoding="utf-8"), ctype)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/intake":
            self._html("<h1>Not found</h1>", 404)
            return
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        fields = {k: (v[0] if v else "") for k, v in parse_qs(raw, keep_blank_values=True).items()}
        errors = validate_job(fields)
        if errors:
            self._text(json.dumps({"error": "; ".join(errors)}), "application/json", 400)
            return
        row = save_job(JOBS, fields)
        self._text(json.dumps({"id": row["id"], "status": row["status"]}), "application/json")

    def do_GET(self):
        parsed = urlparse(self.path)
        q = parse_qs(parsed.query)
        work = Path(q.get("work", [str(DEFAULT_WORK)])[0])
        if parsed.path in {"/", "/dashboard"}:
            result = run_scan(work)
            totals = result.totals()
            rows = "".join(
                f"<tr><td>{r['n']}</td><td>{r['name']}</td><td>{r['status']}</td><td>{r['count']}</td></tr>"
                for r in result.scorecard()
            )
            plans = "".join(
                f"<li><strong>{name}</strong> — {p['price']} · {p['repos']} repo · {p['cadence']}</li>"
                for name, p in PLANS.items()
            )
            self._html(
                f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Launch bot Audit</title>
<style>
 body {{ font: 15px/1.45 ui-sans-serif, system-ui; margin: 2rem; max-width: 900px; color: #111 }}
 table {{ border-collapse: collapse; width: 100% }}
 td, th {{ border-bottom: 1px solid #ddd; padding: 6px 8px; text-align: left }}
 .muted {{ color: #555 }}
 a {{ color: #1158c7 }}
</style></head>
<body>
<h1>Launch bot Audit</h1>
<p class="muted">One engine. Three surfaces: Claude skill, done-for-you service, local SaaS shell.</p>
<p><a href="/buy">Buy Launch Audit — $790</a> · <a href="/trust">Trust</a> · <a href="/sample-client.md">Sample</a></p>
<p>Target: <code>{work}</code> · {totals['proposed']} proposed · {totals['none_found']} none-found · {totals['related']} related</p>
<p>
  <a href="/report.md?work={work}">Technical report</a> ·
  <a href="/client.md?work={work}">Client report</a> ·
  <a href="/api/scorecard?work={work}">JSON scorecard</a>
</p>
<table><thead><tr><th>#</th><th>Check</th><th>Status</th><th>Count</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Pricing (sell the service now; SaaS when cadence is real)</h2>
<ul>{plans}</ul>
<p class="muted">Not a pentest. Cadence stays off until a human reviews a dry run.</p>
</body></html>"""
            )
            return
        if parsed.path in {"/buy", "/launch"}:
            self._file(ROOT / "saas" / "static" / "buy.html", "text/html; charset=utf-8")
            return
        if parsed.path == "/report.md":
            self._text(render_technical(run_scan(work)))
            return
        if parsed.path == "/client.md":
            self._text(render_client(run_scan(work), client_name="Prospect"))
            return
        if parsed.path == "/sample-client.md":
            self._file(ROOT / "service" / "sample" / "sample-client.md", "text/markdown; charset=utf-8")
            return
        if parsed.path == "/invoice.md":
            self._file(ROOT / "service" / "invoice.md", "text/markdown; charset=utf-8")
            return
        if parsed.path == "/offer.md":
            self._file(ROOT / "service" / "OFFER.md", "text/markdown; charset=utf-8")
            return
        if parsed.path == "/api/scorecard":
            result = run_scan(work)
            self._text(
                json.dumps({"totals": result.totals(), "scorecard": result.scorecard()}, indent=2),
                "application/json",
            )
            return
        if parsed.path == "/api/launch-config":
            link = payment_link()
            self._text(
                json.dumps({"sku": "launch-audit", "amount_usd": 790, "stripe_payment_link": link or None}),
                "application/json",
            )
            return
        if parsed.path == "/health":
            self._text(json.dumps({"ok": True, "buy": "/buy"}), "application/json")
            return
        if parsed.path == "/trust":
            trust = ROOT / "saas" / "static" / "trust.html"
            self._html(trust.read_text(encoding="utf-8") if trust.exists() else "<h1>Trust</h1>")
            return
        self._html("<h1>Not found</h1>", 404)


def main() -> int:
    host = "127.0.0.1"
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"Launch bot Audit SaaS shell http://{host}:{port}", flush=True)
    print(f"Buy: http://{host}:{port}/buy", flush=True)
    httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
