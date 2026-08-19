"""Static 20-point scanner. Always emits 20 CheckResults. Never N/A."""

from __future__ import annotations

import ast
import re
from collections import defaultdict
from pathlib import Path

from engine.models import CHECKS, AuditResult, CheckResult, Finding

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    ".lba",
    "baselines",
    "work",
    "__pycache__",
    ".venv",
    "venv",
}
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rb", ".php", ".vue", ".mjs", ".cjs"}
UI_EXT = {".ts", ".tsx", ".js", ".jsx", ".vue"}
CONFIG_ENV = {".env", ".env.local", ".env.production", ".env.development"}
SECRET_PAT = re.compile(
    r"(?i)(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{16,}|"
    r"-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|"
    r"(?:^|[^A-Za-z0-9])(?:api[_-]?key|secret(?:_key)?|password|token)\s*[:=]\s*['\"]?[^'\"\s#]{8,})"
)
ENV_SECRET_LINE = re.compile(
    r"(?i)^[A-Z0-9_]*(SECRET|PASSWORD|TOKEN|API[_-]?KEY)[A-Z0-9_]*\s*=\s*\S{8,}"
)
PLACEHOLDER_VAL = re.compile(r"^(changeme|xxx+|your[-_].+|todo|replace.?me)?$", re.I)
CATCH_EMPTY = re.compile(r"catch\s*\([^)]*\)\s*\{\s*\}|catch\s*\{\s*\}|\.catch\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\)")
EMPTY_THEN = re.compile(r"\.(then|finally)\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\)")
FETCH_CALL = re.compile(r"\b(fetch|axios|got)\s*[\.(]")
CONNECT_CALL = re.compile(r"\bconnect\s*\(")
DB_IN_HANDLER = re.compile(
    r"\b(prisma|drizzle|knex|mongoose|sequelize|\.query\(|sql`|SELECT |INSERT |UPDATE |DELETE FROM)\b",
    re.I,
)
SYNC_IO = re.compile(r"\b(readFileSync|writeFileSync|existsSync|readdirSync|statSync|execSync|openSync)\b")
MONEY_FLOAT = re.compile(
    r"\b(price|amount|balance|cost|fee|total_cents|usd)\b[^\n]{0,40}\b(float|number|decimal)\b",
    re.I,
)
MONEY_JS = re.compile(r"\b(price|amount|balance|cost)\s*[:=]\s*\d+\.\d+")
DATE_STORE = re.compile(r"\b(created_at|updated_at|createdAt|updatedAt)\s*[:=]\s*['\"][^'\"]+['\"]")
ISO_HINT = re.compile(r"\d{4}-\d{2}-\d{2}T")
RETRY = re.compile(r"\b(retry|retries|retryable|backoff|exponential|RETRY_DELAYS(?:_MS)?)\b", re.I)
AUTH = re.compile(r"\b(auth|session|jwt|bearer|requireUser|getServerSession|middleware)\b", re.I)
PAGINATION = re.compile(r"\b(limit|cursor|page|offset|per_page|pageSize)\b")
SDK_CTOR = re.compile(
    r"\b(new\s+(Stripe|OpenAI|S3Client|Twilio)|createClient\s*\(|fetchAccessToken\s*\(|VoiceProvider\b)"
)
ROUTE_FILE = re.compile(r"(^|/)(route\.(ts|js)|pages/api/|.*/api/.*\.(ts|js|py))$")


def _match_path(rel_path: str, patterns: list[str] | None) -> bool:
    if not patterns:
        return False
    for pat in patterns:
        pat = pat.strip().strip("/")
        if not pat:
            continue
        if rel_path == pat or rel_path.startswith(pat + "/") or rel_path.endswith("/" + pat):
            return True
        if "*" in pat:
            rx = re.escape(pat).replace(r"\*", ".*")
            if re.fullmatch(rx, rel_path):
                return True
    return False


def iter_files(root: Path, allow: list[str] | None = None, deny: list[str] | None = None) -> list[Path]:
    out = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        r = rel(root, p)
        if deny and _match_path(r, deny):
            continue
        if allow and not _match_path(r, allow):
            continue
        out.append(p)
    return out


def rel(root: Path, p: Path) -> str:
    try:
        return p.relative_to(root).as_posix()
    except ValueError:
        return p.as_posix()


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def py_functions_over(path: Path, text: str, limit: int) -> list[tuple[int, str, int]]:
    hits = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return hits
    lines = text.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno) or node.lineno
            n = end - node.lineno + 1
            if n > limit:
                hits.append((node.lineno, node.name, n))
    _ = lines
    return hits


def ts_functions_over(text: str, limit: int) -> list[tuple[int, str, int]]:
    """Brace-count heuristic for function / const fn = () => { }."""
    hits = []
    for m in re.finditer(
        r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{|"
        r"(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>\s*\{",
        text,
    ):
        name = m.group(1) or m.group(2) or "anonymous"
        start = m.end() - 1
        depth = 0
        i = start
        while i < len(text):
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    nlines = text.count("\n", m.start(), i) + 1
                    if nlines > limit:
                        hits.append((line_of(text, m.start()), name, nlines))
                    break
            i += 1
    return hits


def detect_stack(root: Path, files: list[Path]) -> str:
    names = {p.name for p in files}
    rels = {rel(root, p) for p in files}
    bits = []
    if "package.json" in names:
        bits.append("Node")
    if any(r.startswith("app/") for r in rels):
        bits.append("Next.js App Router")
    if any(p.suffix == ".py" for p in files):
        bits.append("Python")
    if any("route.ts" in r or r.startswith("app/api") for r in rels):
        bits.append("has API routes")
    else:
        bits.append("no first-party API routes detected")
    return ", ".join(bits) or "unknown"


def _result(n: int, findings: list[Finding], note: str) -> CheckResult:
    name = CHECKS[n - 1][1]
    in_scope = [f for f in findings if f.kind == "in-scope"]
    status = "proposed" if in_scope else "none-found"
    return CheckResult(number=n, name=name, status=status, findings=findings, note=note)


def _apply_waivers(findings: list[Finding], waivers: list[dict] | None) -> list[Finding]:
    if not waivers:
        return findings
    kept: list[Finding] = []
    for f in findings:
        waived = False
        for w in waivers:
            if int(w.get("check", -1)) != f.check:
                continue
            path = str(w.get("path") or "")
            line = w.get("line")
            if path and f.path != path:
                continue
            if line is not None and int(line) != f.line:
                continue
            waived = True
            break
        if not waived:
            kept.append(f)
    return kept


def scan_tree(
    root: Path,
    target: str = "local",
    branch: str = "local",
    pin_sha: str = "",
    allow: list[str] | None = None,
    deny: list[str] | None = None,
    waivers: list[dict] | None = None,
) -> AuditResult:
    root = root.resolve()
    files = iter_files(root, allow=allow, deny=deny)
    texts = {p: read_text(p) for p in files}
    code_files = [p for p in files if p.suffix in CODE_EXT]
    results: list[CheckResult] = []
    related: list[Finding] = []

    # 1 duplicate utility functions (same export name in 2+ files)
    exports: dict[str, list[tuple[Path, int]]] = defaultdict(list)
    export_re = re.compile(r"export\s+(?:async\s+)?(?:function|const)\s+(\w+)")
    py_def = re.compile(r"^def\s+(\w+)\s*\(", re.M)
    for p in code_files:
        t = texts[p]
        for m in export_re.finditer(t):
            exports[m.group(1)].append((p, line_of(t, m.start())))
        if p.suffix == ".py":
            for m in py_def.finditer(t):
                exports[m.group(1)].append((p, line_of(t, m.start())))
    f1: list[Finding] = []
    for name, locs in exports.items():
        uniq = {rel(root, p) for p, _ in locs}
        if name in {"cn", "main", "handler", "GET", "POST", "PUT", "DELETE"}:
            continue
        if len(uniq) >= 2:
            p0, l0 = locs[0]
            f1.append(
                Finding(
                    1,
                    rel(root, p0),
                    l0,
                    f"`{name}` also defined in {', '.join(sorted(uniq)[1:])}",
                    "Keep one implementation and import it.",
                    severity="low",
                )
            )
    results.append(_result(1, f1, "Compared exported / top-level function names across files."))

    # 2 secrets
    f2: list[Finding] = []
    for p, t in texts.items():
        if p.suffix in {".md", ".svg", ".lock"}:
            continue
        if p.name.endswith(".example") or p.name == ".env.example":
            continue
        for m in SECRET_PAT.finditer(t):
            val = m.group(0)
            if PLACEHOLDER_VAL.search(val.split("=")[-1].strip().strip("'\"")):
                continue
            if "process.env" in val or "${" in val:
                continue
            f2.append(
                Finding(
                    2,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Possible committed secret or hardcoded credential.",
                    "Move to env; rotate if the value is real.",
                    severity="high",
                )
            )
        if p.name.startswith(".env") or p.suffix == ".env":
            for i, line in enumerate(t.splitlines(), 1):
                if ENV_SECRET_LINE.match(line.strip()):
                    rhs = line.split("=", 1)[-1].strip().strip("'\"")
                    if PLACEHOLDER_VAL.match(rhs) or not rhs:
                        continue
                    if any(f.path == rel(root, p) and f.line == i for f in f2):
                        continue
                    f2.append(
                        Finding(
                            2,
                            rel(root, p),
                            i,
                            "Possible committed secret or hardcoded credential.",
                            "Move to env; rotate if the value is real.",
                            severity="high",
                        )
                    )
    results.append(_result(2, f2, "Scanned env and source for key-like literals. Placeholders ignored."))

    # 3 functions > 400
    f3: list[Finding] = []
    largest = (0, "", "")
    for p in code_files:
        t = texts[p]
        hits = py_functions_over(p, t, 400) if p.suffix == ".py" else ts_functions_over(t, 400)
        for lineno, name, nlines in hits:
            f3.append(
                Finding(
                    3,
                    rel(root, p),
                    lineno,
                    f"`{name}` is {nlines} lines.",
                    "Split into smaller functions.",
                    severity="low",
                )
            )
        approx = len(t.splitlines())
        if approx > largest[0]:
            largest = (approx, rel(root, p), p.name)
    note3 = f"Largest file ~{largest[0]} lines ({largest[1]})." if largest[0] else "No code files."
    results.append(_result(3, f3, note3))

    # 4 components > 200
    f4: list[Finding] = []
    for p in files:
        if p.suffix not in {".tsx", ".jsx", ".vue"}:
            continue
        n = len(texts[p].splitlines())
        if n > 200:
            f4.append(
                Finding(
                    4,
                    rel(root, p),
                    1,
                    f"Component file is {n} lines.",
                    "Split presentational pieces out.",
                    severity="low",
                )
            )
    results.append(_result(4, f4, "Measured .tsx/.jsx/.vue file length (component proxy)."))

    # 5 dead code — empty then/finally, unused exported logo-like files (never imported)
    f5: list[Finding] = []
    all_code = "\n".join(texts[p] for p in code_files)
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        for m in EMPTY_THEN.finditer(t):
            f5.append(
                Finding(
                    5,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Empty `.then` / `.finally`.",
                    "Remove the empty handler.",
                    severity="low",
                    finding_id="L-empty-then",
                )
            )
        stem = p.stem
        if stem[0:1].isupper() and p.suffix in {".tsx", ".jsx"} and p.name not in {"page.tsx", "layout.tsx", "loading.tsx", "error.tsx"}:
            imported = re.search(rf"from\s+['\"][^'\"]*{re.escape(stem)}['\"]", all_code)
            default_imp = re.search(rf"import\s+{re.escape(stem)}\b", all_code)
            if not imported and not default_imp and "export default" in t:
                # file imports itself via relative name only if others mention it
                mentions = all_code.count(stem)
                if mentions <= 1:
                    f5.append(
                        Finding(
                            5,
                            rel(root, p),
                            1,
                            f"`{stem}` does not appear imported elsewhere.",
                            "Delete or wire it up.",
                            severity="low",
                            finding_id="L-unused-component",
                        )
                    )
    results.append(_result(5, f5, "Empty promise handlers and default-exported components with no import."))

    # 6 silent catch
    f6: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        for m in CATCH_EMPTY.finditer(t):
            f6.append(
                Finding(
                    6,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Empty catch swallows errors.",
                    "Log, toast, or rethrow.",
                    severity="medium",
                )
            )
    results.append(_result(6, f6, "Empty catch bodies. Toasts/rethrows are not hits."))

    # 7 UI fetch without loading/error nearby
    f7: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in UI_EXT:
            continue
        if not FETCH_CALL.search(t) and not CONNECT_CALL.search(t):
            continue
        has_load = bool(re.search(r"\b(loading|isLoading|isConnecting|pending)\b", t))
        has_err = bool(re.search(r"\b(error|onError|toast\.error|catch)\b", t))
        if not has_load or not has_err:
            m = FETCH_CALL.search(t) or CONNECT_CALL.search(t)
            missing = []
            if not has_load:
                missing.append("loading")
            if not has_err:
                missing.append("error")
            f7.append(
                Finding(
                    7,
                    rel(root, p),
                    line_of(t, m.start()) if m else 1,
                    f"Network call without {'/'.join(missing)} state.",
                    "Add pending UI and an error path.",
                    severity="medium",
                    finding_id="M-ui-states",
                )
            )
    results.append(_result(7, f7, "Client fetch/connect must have both loading and error signals."))

    # 8 db in handlers
    f8: list[Finding] = []
    for p, t in texts.items():
        r = rel(root, p)
        if not ROUTE_FILE.search(r) and "pages/api" not in r and "/api/" not in r:
            continue
        if DB_IN_HANDLER.search(t):
            m = DB_IN_HANDLER.search(t)
            f8.append(
                Finding(
                    8,
                    r,
                    line_of(t, m.start()) if m else 1,
                    "Datastore query in a route handler.",
                    "Move to a repository / query module.",
                    severity="low",
                )
            )
    results.append(_result(8, f8, "Looked at route/api files for inline SQL/ORM."))

    # 9 sync io
    f9: list[Finding] = []
    for p, t in texts.items():
        r = rel(root, p)
        if not (ROUTE_FILE.search(r) or "pages/api" in r or p.name in {"page.tsx", "page.js"}):
            continue
        for m in SYNC_IO.finditer(t):
            f9.append(
                Finding(
                    9,
                    r,
                    line_of(t, m.start()),
                    f"Synchronous I/O `{m.group(0)}` on a request path.",
                    "Use async I/O.",
                    severity="medium",
                )
            )
    results.append(_result(9, f9, "Sync fs/exec on route or page handlers."))

    # 10 list endpoints no pagination
    f10: list[Finding] = []
    for p, t in texts.items():
        r = rel(root, p)
        if not (ROUTE_FILE.search(r) or "pages/api" in r):
            continue
        if re.search(r"\b(GET|list|findMany|SELECT )\b", t) and not PAGINATION.search(t):
            if re.search(r"findMany|SELECT |res\.json\(\s*\[|\.all\(", t):
                f10.append(
                    Finding(
                        10,
                        r,
                        1,
                        "Collection-style handler with no limit/cursor/page.",
                        "Add cursor or page+limit.",
                        severity="medium",
                    )
                )
    results.append(_result(10, f10, "API/route files that look like lists without pagination tokens."))

    # 11 inconsistent response shapes — compare res.json / NextResponse.json keys
    f11: list[Finding] = []
    shapes = []
    json_re = re.compile(r"(?:NextResponse\.json|res\.json|Response\.json)\(\s*(\{[^;]{0,200}\}|\[[^\]]*\])")
    for p, t in texts.items():
        r = rel(root, p)
        if not (ROUTE_FILE.search(r) or "pages/api" in r):
            continue
        for m in json_re.finditer(t):
            blob = m.group(1)
            keys = tuple(sorted(re.findall(r"(\w+)\s*:", blob))) if blob.startswith("{") else ("array",)
            shapes.append((r, line_of(t, m.start()), keys))
    uniq = {s[2] for s in shapes}
    if len(uniq) >= 2:
        r0, l0, k0 = shapes[0]
        f11.append(
            Finding(
                11,
                r0,
                l0,
                f"Response key sets differ: {sorted(uniq)}",
                "Normalize on `{ data }` / `{ error }`.",
                severity="low",
            )
        )
    results.append(_result(11, f11, "Compared JSON payloads in route handlers."))

    # 12 money floats
    f12: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in CODE_EXT and p.suffix not in {".sql", ".prisma"}:
            continue
        if re.search(r"emotion|prosody|score", t) and not re.search(r"\b(price|amount|balance)\b", t):
            continue
        for m in list(MONEY_FLOAT.finditer(t)) + list(MONEY_JS.finditer(t)):
            f12.append(
                Finding(
                    12,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Money-like field stored or typed as a float.",
                    "Store integer cents.",
                    severity="high",
                )
            )
    results.append(_result(12, f12, "Emotion scores are not money."))

    # 13 dates as plain strings
    f13: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in CODE_EXT | {".sql", ".prisma"}:
            continue
        for m in DATE_STORE.finditer(t):
            snippet = m.group(0)
            if ISO_HINT.search(snippet) or "toISOString" in t[m.start() : m.start() + 80]:
                continue
            if "toLocale" in snippet:
                continue
            f13.append(
                Finding(
                    13,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Timestamp assigned a non-ISO string literal.",
                    "Persist ISO-8601 (or a real datetime type).",
                    severity="low",
                )
            )
    results.append(_result(13, f13, "Display formatting of Date objects is not storage."))

    # 14 external no retry
    f14: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        if FETCH_CALL.search(t) or "fetchAccessToken" in t:
            if not RETRY.search(t):
                m = FETCH_CALL.search(t) or re.search(r"fetchAccessToken", t)
                f14.append(
                    Finding(
                        14,
                        rel(root, p),
                        line_of(t, m.start()) if m else 1,
                        "External call with no retry/backoff nearby.",
                        "Retry transient 5xx/network with backoff; do not retry 4xx.",
                        severity="medium",
                        finding_id="M-retry",
                    )
                )
    results.append(_result(14, f14, "User-facing Retry without automatic backoff is still a hit."))

    # 15 stale comments — TODO/FIXME mismatch is weak; look for "DEPRECATED" on live exports
    f15: list[Finding] = []
    stale = re.compile(r"//\s*(DEPRECATED|no longer|unused)\b", re.I)
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        for m in stale.finditer(t):
            f15.append(
                Finding(
                    15,
                    rel(root, p),
                    line_of(t, m.start()),
                    "Comment claims deprecation/unused; confirm or delete the code.",
                    "Update or remove the comment and the dead path.",
                    severity="low",
                )
            )
    results.append(_result(15, f15, "Only flags comments that claim the next code is dead/deprecated."))

    # 16 unvalidated input on handlers
    f16: list[Finding] = []
    for p, t in texts.items():
        r = rel(root, p)
        if not (ROUTE_FILE.search(r) or "pages/api" in r):
            continue
        takes_input = bool(re.search(r"req\.(body|query|params)|request\.json|searchParams", t))
        validates = bool(re.search(r"\b(zod|yup|joi|valibot|safeParse|parse\()\b", t))
        if takes_input and not validates:
            f16.append(
                Finding(
                    16,
                    r,
                    1,
                    "Handler reads body/query without a schema parse.",
                    "Validate with zod (or similar) before use.",
                    severity="high",
                )
            )
    results.append(_result(16, f16, "Env-sourced tokens are not user input."))

    # 17 API routes missing auth
    f17: list[Finding] = []
    api_files = []
    for p, t in texts.items():
        r = rel(root, p)
        if ROUTE_FILE.search(r) or "pages/api" in r:
            api_files.append((p, t, r))
            if not AUTH.search(t):
                f17.append(
                    Finding(
                        17,
                        r,
                        1,
                        "API route has no auth/session check in-file.",
                        "Require a session or signed token before side effects.",
                        severity="high",
                    )
                )
    # related: page-level token broker
    for p, t in texts.items():
        if p.name in {"page.tsx", "page.js"} and re.search(r"getAccessToken|fetchAccessToken|accessToken", t):
            related.append(
                Finding(
                    17,
                    rel(root, p),
                    1,
                    "Page mints or passes a third-party access token with no session gate.",
                    "If public, gate the mint. If private, keep the URL closed.",
                    kind="related",
                    severity="high",
                    finding_id="H-1",
                )
            )
    note17 = "No API routes." if not api_files else f"{len(api_files)} API/route file(s)."
    results.append(_result(17, f17, note17))

    # 18 missing indexes — prisma / SQL where without index mention
    f18: list[Finding] = []
    for p, t in texts.items():
        if p.suffix not in {".prisma", ".sql"} and p.name not in {"schema.prisma"}:
            continue
        if "model " in t or "CREATE TABLE" in t.upper():
            if not re.search(r"\b(@@index|INDEX |index\()", t):
                f18.append(
                    Finding(
                        18,
                        rel(root, p),
                        1,
                        "Schema defines tables/models but no indexes.",
                        "Index columns used in WHERE/JOIN.",
                        severity="medium",
                    )
                )
    results.append(_result(18, f18, "No schema files means none found."))

    # 19 N+1 — await inside for/map over query results
    f19: list[Finding] = []
    n1 = re.compile(r"for\s*\([^)]+\)\s*\{[^}]{0,400}await\s+", re.S)
    n1b = re.compile(r"\.(map|forEach)\(\s*(?:async\s*)?\([^)]*\)\s*=>\s*\{[^}]{0,300}await\s+", re.S)
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        if not re.search(r"\b(findMany|SELECT |prisma|query)\b", t):
            continue
        for rx in (n1, n1b):
            for m in rx.finditer(t):
                f19.append(
                    Finding(
                        19,
                        rel(root, p),
                        line_of(t, m.start()),
                        "Await inside a loop next to a query — possible N+1.",
                        "Batch or include the relation in the parent query.",
                        severity="medium",
                    )
                )
    results.append(_result(19, f19, "In-memory map over an SDK array is not N+1."))

    # 20 SDK init in more than one place
    f20: list[Finding] = []
    sites: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for p, t in texts.items():
        if p.suffix not in CODE_EXT:
            continue
        for m in SDK_CTOR.finditer(t):
            sites[m.group(0)].append((rel(root, p), line_of(t, m.start())))
    for ctor, locs in sites.items():
        uniq = {path for path, _ in locs}
        if len(uniq) >= 2:
            path, line = locs[0]
            f20.append(
                Finding(
                    20,
                    path,
                    line,
                    f"`{ctor}` constructed in {sorted(uniq)}",
                    "Initialize once and inject.",
                    severity="low",
                )
            )
    results.append(_result(20, f20, "Recorded construction sites even when unique."))

    assert len(results) == 20
    if waivers:
        rebuilt: list[CheckResult] = []
        for c in results:
            kept = _apply_waivers(c.findings, waivers)
            rebuilt.append(_result(c.number, kept, c.note))
        results = rebuilt
        related = _apply_waivers(related, waivers)
    return AuditResult(
        target=target,
        branch=branch,
        pin_sha=pin_sha,
        stack=detect_stack(root, files),
        checks=results,
        related=related,
    )
