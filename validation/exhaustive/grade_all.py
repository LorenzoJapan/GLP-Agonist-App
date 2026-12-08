"""Grade every possible intake (20,736 after the round 9 BMI split) with the round 7 grader (strict) and audit chips.
Usage: python3 grade_all.py <ranked.json>"""
import json, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "round9"))
from independent_grader import grade
CHIP = {"Approved for chronic weight management": "weight", "Also shown to help lower cardiovascular risk": "cv",
        "Also approved for moderate-to-severe sleep apnea": "osa", "Also approved to help slow chronic kidney disease": "ckd",
        "Approved for MASH": "mash", "Approved for type 2 diabetes": "t2d"}
def ok_claim(p, brand, kind):
    co = set(p["comorbidities"]); t2d = p["diabetesStatus"] == "type2"; bmi = p["bmiRange"]
    obese = bmi in ("30-34", "35plus", "unsure")
    wok = obese or (bmi == "27-29" and (bool(co & {"bp", "cholesterol", "sleep-apnea", "cardiovascular"}) or t2d))
    return {"weight": wok and brand in ("Wegovy", "Zepbound", "Wegovy (pill)", "Foundayo"),
            "cv": "cardiovascular" in co and ((brand in ("Wegovy", "Wegovy (pill)") and wok) or (t2d and brand in ("Ozempic", "Mounjaro", "Ozempic (pill)"))),
            "osa": "sleep-apnea" in co and obese and brand == "Zepbound",
            "ckd": "ckd" in co and t2d and brand == "Ozempic",
            "mash": "mash" in co and brand == "Wegovy",
            "t2d": t2d and brand in ("Ozempic", "Mounjaro", "Ozempic (pill)")}[kind]
data = json.load(open(sys.argv[1]))
b = collections.Counter(); examples = collections.defaultdict(list); chips = collections.Counter(); alt_off = collections.Counter(); branch_exact = collections.defaultdict(collections.Counter)
for r in data:
    p, g = r["p"], grade(r["p"]); top = r["shown"][0]["brand"]
    if g["edge"]: k = "edge_flagged" if r["fallback"] else "edge_confident_pick"
    elif r["fallback"]: k = "missed_onlabel"
    elif top in g["primary"]: k = "exact"
    elif top in g["acceptable"]: k = "acceptable"
    elif g["branch"] == "diagnosis-only": k = "diagnosis_only"
    else: k = "mismatch"
    b[k] += 1; branch_exact[g["branch"]][k] += 1
    if k not in ("exact", "edge_flagged") and len(examples[k]) < 400: examples[k].append((p, top, sorted(g["primary"]), sorted(g["acceptable"]), g["branch"]))
    if not r["fallback"]:
        for i, s in enumerate(r["shown"]):
            if i and not g["edge"] and s["brand"] not in g["acceptable"]: alt_off[s["brand"]] += 1
            for c in s["reasons"]:
                for pre, kind in CHIP.items():
                    if c.startswith(pre) and not ok_claim(p, s["brand"], kind): chips[(s["brand"], pre)] += 1
n = len(data)
print("N", n, dict(b))
print("correct behavior %.1f%%" % (100 * (b["exact"] + b["acceptable"] + b["edge_flagged"] + b["diagnosis_only"]) / n))
print("by branch", {k: dict(v) for k, v in branch_exact.items()})
print("alternates outside grader acceptable set:", dict(alt_off))
print("chip claim errors:", dict(chips))
json.dump({k: v for k, v in examples.items()}, open(sys.argv[1].replace(".json", "_examples.json"), "w"), indent=0)
