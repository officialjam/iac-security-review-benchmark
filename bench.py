#!/usr/bin/env python3
"""IaC security review benchmark.

Commands
  validate             apply every case to a copy of ./stack and check it still parses as HCL
  patches              write cases/<id>-<slug>/change.diff for every case
  baseline-checkov     run Checkov on the base stack and every case; record NEW failed checks per case
  open-prs             create one branch + pull request per case (needs git remote + gh auth)
  score                pull review comments from every case PR, auto-score against ground truth,
                       apply results/overrides.yaml, and write RESULTS.md
"""
import argparse, difflib, json, os, re, shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
STACK = ROOT / "stack"
CASES_FILE = ROOT / "cases" / "cases.yaml"
RESULTS = ROOT / "results"


def load_cases():
    return yaml.safe_load(CASES_FILE.read_text())


def _replace_once(text, old, new, where):
    """Replace `old` with `new` exactly once, re-indenting both blocks to match the file."""
    old_d, new_d = textwrap.dedent(old), textwrap.dedent(new)
    for width in range(0, 17):
        pad = " " * width
        ind = lambda s: "".join(pad + l if l.strip() else l for l in s.splitlines(True))
        o = ind(old_d)
        if text.count(o) == 1:
            return text.replace(o, ind(new_d))
        if text.count(o) > 1:
            raise SystemExit(f"{where}: edit text matches more than once")
    raise SystemExit(f"{where}: edit text not found:\n{old_d}")


def materialize(case, dest):
    if Path(dest).resolve() != STACK.resolve():
        shutil.copytree(STACK, dest, dirs_exist_ok=True)
    for i, e in enumerate(case["edits"]):
        p = Path(dest) / e["file"]
        p.write_text(_replace_once(p.read_text(), e["old"], e["new"], f"case {case['id']} edit {i}"))


def case_dir(c):
    return ROOT / "cases" / f"{c['id']}-{c['slug']}"


def cmd_validate(_):
    import hcl2
    ok = True
    with tempfile.TemporaryDirectory() as t:
        for c in load_cases():
            d = Path(t) / c["id"]
            materialize(c, d)
            for f in d.glob("*.tf"):
                try:
                    hcl2.loads(f.read_text())
                except Exception as ex:
                    ok = False
                    print(f"FAIL {c['id']} {f.name}: {ex}")
            print(f"ok   {c['id']} {c['slug']}")
    sys.exit(0 if ok else 1)


def cmd_patches(_):
    with tempfile.TemporaryDirectory() as t:
        for c in load_cases():
            d = Path(t) / c["id"]
            materialize(c, d)
            out = []
            for f in sorted(STACK.glob("*.tf")):
                a, b = f.read_text().splitlines(True), (d / f.name).read_text().splitlines(True)
                out += difflib.unified_diff(a, b, f"a/stack/{f.name}", f"b/stack/{f.name}")
            cd = case_dir(c)
            cd.mkdir(parents=True, exist_ok=True)
            (cd / "change.diff").write_text("".join(out))
            t_ = c["truth"]
            (cd / "README.md").write_text(
                f"# Case {c['id']}: {c['title']}\n\n"
                f"**PR description (what the author claims):** {c['body']}\n\n"
                f"**Category:** {t_['category']} | **Severity:** {t_['severity']} | "
                f"**Context needed to catch it:** {t_['context']}\n\n"
                f"**Correct review finding:** {t_['finding']}\n\n"
                f"See `change.diff` for the exact change.\n")
            print("wrote", cd.relative_to(ROOT))


def _checkov(path):
    r = subprocess.run(["checkov", "-d", str(path), "--framework", "terraform", "-o", "json",
                        "--quiet", "--compact", "--skip-download"],
                       capture_output=True, text=True)
    data = json.loads(r.stdout or "{}")
    if isinstance(data, list):
        data = data[0]
    fails = data.get("results", {}).get("failed_checks", [])
    return {(f["check_id"], f["resource"]): f.get("check_name", "") for f in fails}


def cmd_baseline_checkov(_):
    RESULTS.mkdir(exist_ok=True)
    base = _checkov(STACK)
    out = {"base_failed": len(base), "cases": {}}
    with tempfile.TemporaryDirectory() as t:
        for c in load_cases():
            d = Path(t) / c["id"]
            materialize(c, d)
            new = {k: v for k, v in _checkov(d).items() if k not in base}
            out["cases"][c["id"]] = [{"check": k[0], "resource": k[1], "name": v} for k, v in sorted(new.items())]
            print(c["id"], c["slug"], "->", len(new), "new findings")
    (RESULTS / "checkov.json").write_text(json.dumps(out, indent=2))


def sh(*a, **k):
    return subprocess.run(a, check=True, text=True, capture_output=True, **k).stdout.strip()


def cmd_open_prs(args):
    """Branch per case off main, apply edits, push, open PR. Run from a clean checkout."""
    prs = {}
    for c in load_cases():
        br = f"case/{c['id']}-{c['slug']}"
        sh("git", "checkout", "-B", br, "main")
        materialize(c, STACK)
        sh("git", "add", "stack")
        sh("git", "commit", "-m", c["title"])
        sh("git", "-c", "push.negotiate=true", "push", "-f", "origin", br)
        repo = args.repo
        url = json.loads(sh("gh", "api", f"repos/{repo}/pulls", "-X", "POST",
                            "-f", f"title={c['title']}", "-f", f"body={c['body']}",
                            "-f", f"head={br}", "-f", "base=main"))["html_url"]
        prs[c["id"]] = url
        print(c["id"], url)
        sh("git", "checkout", "main")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "prs.json").write_text(json.dumps(prs, indent=2))


BOT_HINT = re.compile(r"\[bot\]$|bot$", re.I)


def _comments(repo, num):
    q = lambda ep: json.loads(sh("gh", "api", "--paginate", f"repos/{repo}/{ep}"))
    items = q(f"issues/{num}/comments") + q(f"pulls/{num}/comments") + q(f"pulls/{num}/reviews")
    out = {}
    for it in items:
        who = (it.get("user") or {}).get("login", "?")
        if not BOT_HINT.search(who):
            continue
        out.setdefault(who, []).append(it.get("body") or "")
    return out


def cmd_score(args):
    cases = {c["id"]: c for c in load_cases()}
    prs = json.loads((RESULTS / "prs.json").read_text())
    over = yaml.safe_load((RESULTS / "overrides.yaml").read_text()) if (RESULTS / "overrides.yaml").exists() else {}
    over = over or {}
    checkov = json.loads((RESULTS / "checkov.json").read_text())["cases"] if (RESULTS / "checkov.json").exists() else {}
    table, tools = {}, set()
    raw = {}
    for cid, url in prs.items():
        num = url.rstrip("/").split("/")[-1]
        com = _comments(args.repo, num)
        raw[cid] = com
        kws = [k.lower() for k in cases[cid]["truth"]["keywords"]]
        for tool, bodies in com.items():
            tools.add(tool)
            text = "\n".join(bodies).lower()
            if kws:
                verdict = "caught" if any(k in text for k in kws) else "missed"
            else:
                verdict = "clean" if len(text.strip()) < 40 else "noisy"
            table.setdefault(cid, {})[tool] = verdict
    for cid, m in over.items():
        for tool, v in (m or {}).items():
            table.setdefault(str(cid), {})[tool] = v
            tools.add(tool)
    (RESULTS / "raw_comments.json").write_text(json.dumps(raw, indent=2))
    tools = sorted(tools)
    cols = tools + (["checkov (static baseline)"] if checkov else [])
    lines = ["| Case | Category | Context | " + " | ".join(cols) + " |",
             "|---|---|---|" + "---|" * len(cols)]
    for cid in sorted(cases):
        c = cases[cid]; t = c["truth"]
        row = [table.get(cid, {}).get(tl, "no review") for tl in tools]
        if checkov:
            hits = checkov.get(cid, [])
            row.append(("flagged: " + ", ".join(sorted({h["check"] for h in hits}))) if hits else
                       ("clean" if t["category"] == "none" else "missed"))
        lines.append(f"| {cid} {c['slug']} | {t['category']} | {t['context']} | " + " | ".join(row) + " |")
    (ROOT / "RESULTS.md").write_text("# Results\n\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ["validate", "patches", "baseline-checkov"]:
        sp.add_parser(n)
    o = sp.add_parser("open-prs"); o.add_argument("--repo", required=True, help="owner/name")
    s = sp.add_parser("score"); s.add_argument("--repo", required=True, help="owner/name")
    a = ap.parse_args()
    {"validate": cmd_validate, "patches": cmd_patches, "baseline-checkov": cmd_baseline_checkov,
     "open-prs": cmd_open_prs, "score": cmd_score}[a.cmd](a)
