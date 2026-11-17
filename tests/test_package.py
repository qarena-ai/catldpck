"""Package self-test: the shipped example scores exactly as recorded, and planted failures are rejected.

Run from anywhere: python3 -I tests/test_package.py   (prints FAIL lines, then passed n, FAILURES n)
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "tests", "expected.json"), encoding="utf-8") as f:
    E = json.load(f)
ok = bad = 0


def check(name, cond, info=""):
    global ok, bad
    if cond:
        ok += 1
    else:
        bad += 1
        print("FAIL", name, info[:500])


def run(path):
    p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "verifiers", "run_one.py"), E["board"], E["instance"], path],
                       capture_output=True, text=True, timeout=3600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return {"status": "no output", "stderr": p.stderr[-500:]}


res = run(os.path.join(ROOT, E["example"]))
check("example accepted with its recorded score", res.get("status") == E["expected"]["status"] and res.get("score") == E["expected"]["score"],
      json.dumps({k: res.get(k) for k in ("status", "score", "detail", "stderr")}))
with open(os.path.join(ROOT, E["example"]), "rb") as f:
    good = f.read()
planted = {"empty object": b"{}", "truncated file": good[:len(good) // 2], "duplicate key": b'{"a": 1, "a": 1}',
           "not UTF-8": b"\xff\xfe{}", "JSON array": b"[]"}
with tempfile.TemporaryDirectory() as tmp:
    for name, data in planted.items():
        p = os.path.join(tmp, "planted.json")
        with open(p, "wb") as f:
            f.write(data)
        r = run(p)
        check(f"planted failure rejected: {name}", r.get("status") == "rejected", json.dumps(r))
print(f"passed {ok}, FAILURES {bad}")
sys.exit(1 if bad else 0)
