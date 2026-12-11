"""BasisCore client CLI. Uses only files under client/.

  python client/scripts/run_client.py setup PAGE.html host.json OUT.html [--profile production]
  python client/scripts/run_client.py check PAGE.html [PAGE.html ...] [--profile production]
  python client/scripts/run_client.py test [--profile local|production] [--only print,list]

`test` builds one page per command case (tests/runtime/cases/<case>/) with the real page-setup
block, checks it statically, then runs every page in headless Chrome (tests/runtime/runner.js).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client_page_setup import CLIENT_ROOT, apply, check, load_libraries  # noqa: E402

RUNTIME = CLIENT_ROOT / "tests" / "runtime"
CASES = RUNTIME / "cases"
GENERATED = CLIENT_ROOT / "generated"


def build_case_page(name: str, case: dict, body: str, has_page_js: bool, profile: str) -> str:
    html = (
        "<!DOCTYPE html>\n<html lang=\"fa\" dir=\"rtl\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{name}</title>\n<script src=\"/harness.js\"></script>\n</head>\n<body>\n"
        f"{body.rstrip()}\n"
        + (f"<script src=\"/{name}/page.js\"></script>\n" if has_page_js else "")
        + f"<script src=\"/{name}/check.js\"></script>\n</body>\n</html>\n"
    )
    return apply(html, case.get("host", {}), profile)


def build(profile: str, out: Path, only: list[str] | None) -> dict:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy(RUNTIME / "harness.js", out / "harness.js")
    entries, problems = [], []
    for d in sorted(p for p in CASES.iterdir() if p.is_dir()):
        case = json.loads((d / "case.json").read_text(encoding="utf-8"))
        if only and d.name not in only and case["command"] not in only:
            continue
        (out / d.name).mkdir()
        page_js = d / "page.js"
        if page_js.exists():
            shutil.copy(page_js, out / d.name / "page.js")
        shutil.copy(d / "check.js", out / d.name / "check.js")
        if (d / "mocks").is_dir():
            shutil.copytree(d / "mocks", out / "mock" / d.name)
        html = build_case_page(d.name, case, (d / "body.html").read_text(encoding="utf-8"), page_js.exists(), profile)
        for p in check(html, profile):
            problems.append(f"{d.name}: {p}")
        (out / d.name / "index.html").write_text(html, encoding="utf-8")
        entries.append({"name": d.name, "command": case["command"], "title": case.get("title", ""), "page": f"{d.name}/index.html"})
    if problems:
        raise SystemExit("Page setup check failed:\n" + "\n".join(problems))
    manifest = {"profile": profile, "libraries": load_libraries(profile), "cases": entries}
    (out / "cases.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="stage", required=True)
    s = sub.add_parser("setup"); s.add_argument("page", type=Path); s.add_argument("host", type=Path); s.add_argument("out", type=Path); s.add_argument("--profile")
    c = sub.add_parser("check"); c.add_argument("pages", type=Path, nargs="+"); c.add_argument("--profile")
    t = sub.add_parser("test"); t.add_argument("--profile", default="local"); t.add_argument("--only"); t.add_argument("--headed", action="store_true")
    x = p.parse_args()
    if x.stage == "setup":
        html = apply(x.page.read_text(encoding="utf-8"), json.loads(x.host.read_text(encoding="utf-8")), x.profile)
        x.out.write_text(html, encoding="utf-8")
        probs = check(html, x.profile)
        print("\n".join(probs) if probs else f"page setup ok: {x.out}")
        return 1 if probs else 0
    if x.stage == "check":
        bad = 0
        for page in x.pages:
            probs = check(page.read_text(encoding="utf-8"), x.profile)
            bad += bool(probs)
            print(f"{page}: " + ("ok" if not probs else "\n  - " + "\n  - ".join(probs)))
        return 1 if bad else 0
    only = [o.strip() for o in x.only.split(",")] if x.only else None
    out = RUNTIME / ".build" / x.profile
    manifest = build(x.profile, out, only)
    print(f"built {len(manifest['cases'])} case pages for profile '{x.profile}'")
    if not (RUNTIME / "node_modules").exists():
        print("installing runtime test dependencies (npm install) ...")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=RUNTIME, check=True, shell=sys.platform == "win32")
    GENERATED.mkdir(exist_ok=True)
    report = GENERATED / f"runtime-report.{x.profile}.json"
    cmd = ["node", str(RUNTIME / "runner.js"), str(out), "--report", str(report)] + (["--headed"] if x.headed else [])
    return subprocess.run(cmd, cwd=RUNTIME).returncode


if __name__ == "__main__":
    sys.exit(main())
