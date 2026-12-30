"""ProofScan engine: parsing, matching and verdict rules. No AI decides anything here."""
import json, re
from difflib import SequenceMatcher
from pathlib import Path

KB = json.loads((Path(__file__).parent / "ingredients.json").read_text(encoding="utf-8"))
STATUS = {"VER": "Verified", "EVD": "Evidence available", "NS": "Not specified",
          "DU": "Data unavailable", "NV": "Not verified", "CF": "Conflicting information"}
DEFS = {"VER": "Supported by an applicable authoritative source.",
        "EVD": "Supported by scientific research, not necessarily a legal standard.",
        "NS": "No applicable numerical limit was identified in the sources reviewed.",
        "DU": "The relevant information could not be obtained.",
        "NV": "Product-specific compliance cannot be established.",
        "CF": "Sources disagree."}
VERDICT = {"care": "Use with care", "info": "Not enough information",
           "ok": "No flags found in the records checked", "flag": "Official flag found"}
CLAIMS = [(r"organic", "organic", "Organic claim without marks; not verified"),
          (r"natural", "natural", "Vague claim, no evidence stated"),
          (r"eco[- ]?friendly", "eco-friendly", "Vague claim, no evidence stated"),
          (r"chemical[- ]?free", "chemical-free", "Vague claim, no evidence stated"),
          (r"biodegradable", "biodegradable", "Claim stated; no named standard found in the text"),
          (r"recyclable", "recyclable", "Claim stated; no named standard found in the text"),
          (r"recycled", "recycled", "Specific claim, no amount given; not verified"),
          (r"vegan", "vegan", "Claim stated; not verified"),
          (r"cruelty[- ]?free", "cruelty-free", "Claim stated; not verified")]

def nz(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()

ALIASES = sorted(((nz(a), e) for e in KB for a in e["aliases"]), key=lambda x: -len(x[0]))

def match(token):
    t = nz(token)
    for a, e in ALIASES:
        if f" {a} " in f" {t} ":
            return e, False
    for a, e in ALIASES:
        if len(a) >= 6 and SequenceMatcher(None, t, a).ratio() >= 0.85:
            return e, True
    return None, False

def cut(text):
    t = re.sub(r"\s+", " ", text.replace("\r", " "))
    m = re.search(r"ingredients?\s*[:\-]?", t, re.I)
    if m:
        t = t[m.end():]
    return re.split(r"\b(?:directions|how to use|manufactured|marketed|mfd|net (?:wt|qty|content)|best before|store in|warning|caution|batch)\b", t, flags=re.I)[0].strip()

def split_top(text):
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += (ch in "([") - (ch in ")]" and depth > 0)
        if ch in ",;\u2022\u00b7" and depth == 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip().rstrip(".") for x in out if len(x.strip()) > 1]

def claims(text):
    return [(w, note) for rx, w, note in CLAIMS if re.search(rx, text, re.I)]

def analyse(text):
    items = []
    for tok in split_top(text):
        e, approx = match(tok)
        if e is None:
            items.append({"raw": tok, "entry": None, "approx": False, "name": tok,
                          "fn": "We could not identify this ingredient", "status": "DU",
                          "note": "Not verified. We do not guess."})
        else:
            lim = e["limit_may_apply"]
            note = ("Matched approximately, check the spelling. " if approx else "") + (
                "A limit may apply; amount not printed, so compliance cannot be established"
                if lim else "No limit data loaded yet; the rule table is in progress")
            items.append({"raw": tok, "entry": e, "approx": approx, "name": e["name"],
                          "fn": e["function"], "status": "NV" if lim else "DU", "note": note})
    n = len(items)
    k = sum(1 for i in items if i["entry"])
    care = any(i["entry"] and i["entry"]["caution"] for i in items)
    lim = any(i["entry"] and i["entry"]["limit_may_apply"] for i in items)
    if n == 0:
        v, why = "info", "No ingredients were found."
    elif k / n < 0.6:
        v, why = "info", f"We recognised {k} of {n} ingredients, so we cannot give a fuller verdict."
    elif care:
        v, why = "care", "Contains fragrance, which can irritate some skin."
    elif lim or k < n:
        v, why = "info", "Some ingredients may have limits or were not recognised, and amounts are not printed. Limits could not be checked."
    else:
        v, why = "ok", "All ingredients were recognised and none is flagged. Amounts are not printed, so limits were not checked."
    return {"items": items, "n": n, "k": k, "v": v, "why": why,
            "fragrance": any(i["name"] == "Fragrance" for i in items)}

def summary(r):
    known = [i for i in r["items"] if i["entry"] and i["name"] != "Water"]
    top = [f"{i['name']} ({i['fn'][0].lower() + i['fn'][1:]})" for i in known[:2]]
    more = len(known) - len(top)
    l1 = ("Includes " + " and ".join(top) + (f", plus {more} more." if more > 0 else ".")) if top else "We could not recognise the main ingredients."
    u = r["n"] - r["k"]
    l3 = "Amounts are not printed, so ingredient limits could not be verified." + (
        f" {u} ingredient{'s were' if u > 1 else ' was'} not recognised." if u else "")
    return l1, r["why"], l3
