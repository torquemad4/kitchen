#!/usr/bin/env python3
"""Validate per-step amount annotations for Clousto cook cards.

usage: python3 -I validate.py <cards_dir> [id ...]
reads  <cards_dir>/in/<id>.json   (the card as exported)
       <cards_dir>/out/<id>.json  (the annotations)
prints problems; exit 1 if any ERROR.

Annotation file shape:
{
  "id": "<recipe id>",
  "steps": { "<step index>": [ {"at": "<exact substring of the step text>", "q": "<amount>", "n": 1}, ... ] },
  "prep":  { "<prep index>": [ ... same ... ] },
  "flags": [ "<free text: anything that could not be derived reliably>" ]
}
"""
import json, os, re, sys

TAG = re.compile(r"<[^>]*>")


def occurrences(text, at):
    out, i = [], text.find(at)
    while i != -1:
        out.append(i)
        i = text.find(at, i + 1)
    return out


def inside_tag(text, pos):
    # True if pos falls inside a <...> tag
    lt, gt = text.rfind("<", 0, pos), text.rfind(">", 0, pos)
    return lt > gt


def check(cdir, rid):
    errs, warns = [], []
    card = json.load(open(f"{cdir}/in/{rid}.json"))
    p = f"{cdir}/out/{rid}.json"
    if not os.path.exists(p):
        return [f"ERROR {rid}: no annotation file"], []
    try:
        a = json.load(open(p))
    except Exception as e:
        return [f"ERROR {rid}: not valid JSON: {e}"], []
    if a.get("id") != rid:
        errs.append(f"ERROR {rid}: id field is {a.get('id')!r}")
    texts = {"steps": [s["text"] for s in card["steps"]], "prep": list(card.get("prep") or [])}
    total = 0
    for kind in ("steps", "prep"):
        block = a.get(kind) or {}
        if not isinstance(block, dict):
            errs.append(f"ERROR {rid}: {kind} must be an object keyed by index"); continue
        for k, lst in block.items():
            if not k.isdigit() or int(k) >= len(texts[kind]):
                errs.append(f"ERROR {rid}: {kind}[{k}] does not exist"); continue
            text = texts[kind][int(k)]
            seen = set()
            for ann in lst:
                total += 1
                at, q, n = ann.get("at"), ann.get("q"), ann.get("n", 1)
                where = f"{rid} {kind}[{k}] at={at!r}"
                if not at or not isinstance(at, str):
                    errs.append(f"ERROR {where}: missing 'at'"); continue
                if not q or not isinstance(q, str) or not q.strip():
                    errs.append(f"ERROR {where}: missing 'q'"); continue
                if re.fullmatch(r"\(?\s*0+(\.0+)?\s*[a-zA-Z]*\s*\)?", q.strip()):
                    errs.append(f"ERROR {where}: amount is zero ({q!r}) — never show 0")
                if q.strip().startswith("(") or q.strip().endswith(")"):
                    errs.append(f"ERROR {where}: q must not carry its own brackets ({q!r}) — the renderer adds them")
                occ = occurrences(text, at)
                if not occ:
                    errs.append(f"ERROR {where}: 'at' is not an exact substring of the text"); continue
                if not isinstance(n, int) or n < 1 or n > len(occ):
                    errs.append(f"ERROR {where}: n={n} but 'at' occurs {len(occ)} time(s)"); continue
                pos = occ[n - 1] + len(at)
                if inside_tag(text, occ[n - 1]) or inside_tag(text, pos):
                    errs.append(f"ERROR {where}: starts or ends inside an HTML tag")
                if "<" in at or ">" in at:
                    errs.append(f"ERROR {where}: 'at' must not contain HTML tags")
                key = (at, n)
                if key in seen:
                    errs.append(f"ERROR {where}: same occurrence annotated twice (use n)")
                seen.add(key)
    # coverage: every card ingredient should be named at least once by some q or at
    blob = " ".join(
        f"{x.get('at','')} {x.get('q','')}"
        for kind in ("steps", "prep") for lst in (a.get(kind) or {}).values() for x in lst
    ).lower()
    for g in card["ingredients_card"]:
        words = [w for w in re.findall(r"[a-zà-ÿ]{4,}", g["item"].lower())
                 if w not in ("with", "from", "fresh", "dried", "large", "small", "tinned", "chopped", "ground", "plus", "more", "each")]
        if words and not any(w in blob or w[:-1] in blob for w in words):
            warns.append(f"WARN  {rid}: ingredient {g['item']!r} ({g['qty']}) is never annotated — check it is truly never mentioned in a step")
    if total == 0:
        errs.append(f"ERROR {rid}: no annotations at all")
    for f in a.get("flags") or []:
        warns.append(f"FLAG  {rid}: {f}")
    return errs, warns


def main():
    cdir = sys.argv[1]
    ids = sys.argv[2:] or sorted(f[:-5] for f in os.listdir(f"{cdir}/in") if f.endswith(".json"))
    bad = 0
    for rid in ids:
        e, w = check(cdir, rid)
        for x in e + w:
            print(x)
        bad += len(e)
    print(f"-- {len(ids)} card(s), {bad} error(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
