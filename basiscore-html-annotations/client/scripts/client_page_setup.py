"""Client page setup: the client settings JSON (`host`) and the two required libraries.

Every BasisCore client page ends with this block, right before </body>, in this order:
  1. AlaSQL
  2. BasisCore (basiscore.2.39.7.js)
  3. <script>var host = {...};</script>   (the client settings; may hold a RegExp literal)
The runtime reads `host` lazily on window load, so the settings may follow the libraries.
Every <basis> command must carry run="atclient".

This module only knows client rules. It never imports anything from the server part.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

CLIENT_ROOT = Path(__file__).resolve().parents[1]
LIBRARIES_FILE = CLIENT_ROOT / "assets" / "page-setup" / "libraries.json"
START = "<!-- bc-client:page-setup:start -->"
END = "<!-- bc-client:page-setup:end -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
HOST_RE = re.compile(r"^\s*var\s+host\s*=\s*(\{.*\})\s*;?\s*$", re.S)
# a JS RegExp literal used as a value: "key": /pattern/flags
REGEX_VALUE_RE = re.compile(r'(:\s*)(/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[dgimsuy]*)(\s*[,}\n])')
REGEX_STRING_RE = re.compile(r"^/(.+)/([dgimsuy]*)$", re.S)
SKIP_SCRIPT_TYPES = {"text/bc-after-call", "text/template", "application/ld+json", "application/json"}


class PageSetupError(ValueError):
    pass


def load_libraries(profile: str | None = None) -> dict:
    data = json.loads(LIBRARIES_FILE.read_text(encoding="utf-8"))
    name = profile or data["default"]
    if name not in data["profiles"]:
        raise PageSetupError(f"Unknown library profile '{name}'; known: {sorted(data['profiles'])}")
    libs = data["profiles"][name]
    return {"alasql": libs["alasql"], "basiscore": libs["basiscore"]}


def validate_host(host: dict) -> list[str]:
    """Static checks of the client settings JSON, from the verified runtime pitfalls."""
    problems = []
    if not isinstance(host, dict):
        return ["host settings must be a JSON object"]
    allowed = {"debug", "autoRender", "serviceWorker", "settings", "sources", "dbLibPath", "repositories", "push"}
    for key in host:
        if key not in allowed:
            problems.append(f"host key '{key}' is not read by the runtime (keys are case-sensitive): {sorted(allowed)}")
    settings = host.get("settings", {}) or {}
    for key, value in settings.items():
        low = key.lower()
        if low.endswith("verb") and isinstance(value, str) and value != value.upper():
            problems.append(f"setting '{key}' must be upper case ('{value.upper()}'): a lower-case GET is sent with a body")
        if low.startswith("connection."):
            parts = key.split(".", 2)
            if len(parts) < 3 or parts[1].strip().lower() not in {"web", "chunkbased", "websocket", "local", "rest", "push"}:
                problems.append(f"connection key '{key}' must be connection.<web|chunkbased|websocket|local|rest|push>.<name>")
            if isinstance(value, dict):
                verb = value.get("verb")
                if isinstance(verb, str) and verb != verb.upper():
                    problems.append(f"connection '{key}' verb must be upper case")
        if low == "default.dmnid" and (value in ("", 0, None) or (isinstance(value, str) and value.startswith("__"))):
            problems.append("default.dmnid is empty or a placeholder: ask the user for the dmnid")
        if low.endswith("regex"):
            if not (isinstance(value, str) and REGEX_STRING_RE.match(value)):
                problems.append(f"setting '{key}' must be a RegExp written as '/pattern/flags' (it is emitted as a JS RegExp literal)")
            else:
                try:
                    re.compile(REGEX_STRING_RE.match(value).group(1))
                except re.error as e:
                    problems.append(f"setting '{key}' is not a valid pattern: {e}")
    for sid, src in (host.get("sources") or {}).items():
        if isinstance(src, dict):
            if "rows" in src:
                problems.append(f"source '{sid}': use an array of rows or {{data, options}}, not {{rows}}")
            mt = (src.get("options") or {}).get("mergeType")
            if mt is not None and mt not in (0, 1):
                problems.append(f"source '{sid}': mergeType must be the number 0 (replace) or 1 (append)")
        elif not isinstance(src, list):
            problems.append(f"source '{sid}' must be an array of rows or {{data, options}}")
    return problems


def _host_js(host: dict) -> str:
    """JSON, except settings whose key ends in 'regex' become JS RegExp literals."""
    literals: dict[str, str] = {}
    def walk(v):
        if isinstance(v, dict):
            out = {}
            for k, x in v.items():
                if isinstance(k, str) and k.lower().endswith("regex") and isinstance(x, str) and REGEX_STRING_RE.match(x):
                    mark = f"__BC_REGEX_{len(literals)}__"
                    literals[mark] = x
                    out[k] = mark
                else:
                    out[k] = walk(x)
            return out
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v
    text = json.dumps(walk(host), ensure_ascii=False, indent=2).replace("</", "<\\/")
    for mark, lit in literals.items():
        text = text.replace(json.dumps(mark), lit)
    return text


def parse_host_js(text: str) -> dict:
    """Inverse of _host_js: RegExp literals come back as '/pattern/flags' strings."""
    text = REGEX_VALUE_RE.sub(lambda m: m.group(1) + json.dumps(m.group(2)) + m.group(3), text)
    return json.loads(text.replace("<\\/", "</"))


def render_block(host: dict, profile: str | None = None) -> str:
    problems = validate_host(host)
    if problems:
        raise PageSetupError("Invalid client settings:\n- " + "\n- ".join(problems))
    libs = load_libraries(profile)
    return (
        f"{START}\n"
        f'<script src="{libs["alasql"]}"></script>\n'
        f'<script src="{libs["basiscore"]}"></script>\n'
        f"<script>\nvar host = {_host_js(host)};\n</script>\n"
        f"{END}"
    )


def apply(html: str, host: dict, profile: str | None = None) -> str:
    """Put the page-setup block at the end of <body>, right before </body>.

    An existing block (also an old one in <head>) is removed first, so the call is idempotent."""
    block = render_block(host, profile)
    html = re.sub(r"[ \t]*" + BLOCK_RE.pattern + r"[ \t]*\n?", "", html, flags=re.S)
    idx = html.lower().rfind("</body>")
    if idx < 0:
        raise PageSetupError("Page has no </body>; the libraries and client settings go right before </body>")
    before = html[:idx].rstrip(" \t")
    if not before.endswith("\n"):
        before += "\n"
    return before + block + "\n" + html[idx:]


class _Scanner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts: list[dict] = []
        self.basis: list[dict] = []
        self._in_script: dict | None = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "script":
            self._in_script = {"src": a.get("src"), "type": a.get("type", "").strip().lower(), "text": "", "line": self.getpos()[0]}
            self.scripts.append(self._in_script)
        elif tag == "basis":
            self.basis.append({"attrs": a, "line": self.getpos()[0]})

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = None

    def handle_data(self, data):
        if self._in_script is not None:
            self._in_script["text"] += data


def extract_host(html: str) -> dict | None:
    s = _Scanner()
    s.feed(html)
    for sc in s.scripts:
        if not sc["src"]:
            m = HOST_RE.match(sc["text"])
            if m:
                return parse_host_js(m.group(1))
    return None


def check(html: str, profile: str | None = None) -> list[str]:
    """Return every page-setup / activation problem of a client page (empty list = ok)."""
    s = _Scanner()
    s.feed(html)
    problems: list[str] = []
    libs = load_libraries(profile)
    idx = {"host": None, "alasql": None, "basiscore": None}
    host = None
    for i, sc in enumerate(s.scripts):
        if sc["src"]:
            if sc["src"] == libs["alasql"] and idx["alasql"] is None:
                idx["alasql"] = i
            elif sc["src"] == libs["basiscore"] and idx["basiscore"] is None:
                idx["basiscore"] = i
        elif idx["host"] is None and HOST_RE.match(sc["text"]):
            idx["host"] = i
            if sc["type"] == "module":
                problems.append("host is declared in a module script; the runtime cannot see it")
            try:
                host = parse_host_js(HOST_RE.match(sc["text"]).group(1))
                problems += validate_host(host)
            except json.JSONDecodeError as e:
                problems.append(f"host settings are not valid JSON (a RegExp literal is allowed only as a value): {e}")
    names = {"host": "client settings (var host = {...})", "alasql": f"AlaSQL ({libs['alasql']})", "basiscore": f"BasisCore ({libs['basiscore']})"}
    for key, label in names.items():
        if idx[key] is None:
            problems.append(f"missing {label}")
    if None not in idx.values() and not (idx["alasql"] < idx["basiscore"] < idx["host"]):
        problems.append("wrong order: AlaSQL, then BasisCore, then client settings")
    m = BLOCK_RE.search(html)
    if m and not re.match(r"\s*</body>", html[m.end():], re.I):
        problems.append("the page setup block must be the last thing in <body>, right before </body>")
    if idx["basiscore"] is not None:
        for sc in s.scripts[: idx["basiscore"]]:
            if not sc["src"] and sc["type"] not in SKIP_SCRIPT_TYPES and "$bc" in sc["text"]:
                problems.append(f"line {sc['line']}: script uses $bc before the BasisCore library is loaded (make it type=\"text/bc-after-call\" or a function called later)")
    for b in s.basis:
        a = b["attrs"]
        if a.get("run", "").strip().lower() != "atclient":
            problems.append(f"line {b['line']}: <basis core=\"{a.get('core', '?')}\"> has no run=\"atclient\"; the browser ignores it")
        if not a.get("core"):
            problems.append(f"line {b['line']}: <basis> without core")
        if a.get("core", "").lower() == "call":
            if "pageindex" in a:
                problems.append(f"line {b['line']}: client call must not carry pageindex (server only)")
            if host is not None and "connection.web.callcommand" not in (host.get("settings") or {}):
                problems.append("page has a client call but host has no connection.web.callcommand")
    settings = (host or {}).get("settings") or {}
    if "default.binding.regex" in settings:
        body = html[: m.start()] if m else html
        if "[##" in body:
            problems.append("host sets default.binding.regex but the page still has [##...##] tokens; write {##...##}")
    return problems
