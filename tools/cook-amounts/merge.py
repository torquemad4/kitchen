#!/usr/bin/env python3
"""Merge validated annotations into each card's cook JSON.

usage: python3 -I merge.py <cards_dir> <out_sql> [id ...]
reads <cards_dir>/all.json (the D1 export) and <cards_dir>/out/<id>.json.
Writes UPDATE statements to <out_sql>, one per card, guarded on the card's
CURRENT cook text so a card changed since the export is left untouched.
Also writes <cards_dir>/merged/<id>.json for inspection.

Adds ONLY: steps[i].amts and top-level prepAmts. Every other key and value is
checked to be identical after the merge, or the script stops.
"""
import json, os, sys

cdir, out_sql = sys.argv[1], sys.argv[2]
want = set(sys.argv[3:])
rows = {r["id"]: r for r in json.load(open(f"{cdir}/all.json"))[0]["results"]}
os.makedirs(f"{cdir}/merged", exist_ok=True)


def q(s):
    return "'" + s.replace("'", "''") + "'"


stmts, n = [], 0
for rid in sorted(rows):
    if want and rid not in want:
        continue
    p = f"{cdir}/out/{rid}.json"
    if not os.path.exists(p):
        continue
    ann = json.load(open(p))
    orig_text = rows[rid]["cook"]
    orig = json.loads(orig_text)
    cook = json.loads(orig_text)
    for k, lst in (ann.get("steps") or {}).items():
        cook["steps"][int(k)]["amts"] = [{kk: a[kk] for kk in ("at", "q", "n") if kk in a} for a in lst]
    pa = {k: [{kk: a[kk] for kk in ("at", "q", "n") if kk in a} for a in lst]
          for k, lst in (ann.get("prep") or {}).items() if lst}
    if pa:
        cook["prepAmts"] = pa
    # prove nothing else moved
    chk = json.loads(json.dumps(cook))
    chk.pop("prepAmts", None)
    for s in chk["steps"]:
        s.pop("amts", None)
    assert chk == orig, f"{rid}: merge changed something other than amts/prepAmts"
    new_text = json.dumps(cook, ensure_ascii=False)
    json.dump(cook, open(f"{cdir}/merged/{rid}.json", "w"), ensure_ascii=False, indent=1)
    stmts.append(
        f"UPDATE recipes SET cook = {q(new_text)}, updated_at = CURRENT_TIMESTAMP "
        f"WHERE id = {q(rid)} AND cook = {q(orig_text)};"
    )
    n += 1
open(out_sql, "w").write("\n".join(stmts) + "\n")
print(f"{n} card(s) merged -> {out_sql}")
