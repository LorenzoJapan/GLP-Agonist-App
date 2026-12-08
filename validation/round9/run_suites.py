"""Round 9 validation (round 7 suites; BMI 25-29.9 split at 27): 100-case uniform, 50-case fresh sample, 50-per-drug stratified.
Usage: python3 run_suites.py <app.html> <label> <outdir>
"""
import csv, json, random, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_grader import grade, DRUGS

GOALS = ["weight-loss", "diabetes", "both"]
BMIS = ["under25", "25-29", "30-34", "35plus", "unsure"]
DMS = ["none", "prediabetes", "type2"]
DELIVS = ["injection", "oral", "either"]
COMORBS = ["cardiovascular", "bp", "cholesterol", "sleep-apnea", "fatty-liver", "ckd"]
ALIAS = {"Rybelsus": "Ozempic (pill)"}  # round-6 baseline used the old brand name


def profile(rng):
    co = [c for c in COMORBS if rng.random() < 0.22]
    d = dict(goal=rng.choice(GOALS), bmiRange=rng.choice(BMIS), diabetesStatus=rng.choice(DMS), delivery=rng.choice(DELIVS))
    if rng.random() < 0.10:  # round 7c: MASH F2-F3, drawn last so earlier fields are unchanged
        co.append("mash")
    d["comorbidities"] = co or ["none"]
    if d["bmiRange"] == "25-29":  # round 9: split at the label's 27 cutoff, drawn last (25-26.9 is 2/5 of the range)
        d["bmiRange"] = "25-26" if rng.random() < 0.4 else "27-29"
    return d


def suites():
    s = {}
    s["uniform100"] = [profile(random.Random(20260821 + i)) for i in range(100)]
    rng = random.Random(20261120)
    s["fresh50"] = [profile(rng) for _ in range(50)]
    rng = random.Random(7)
    per = []
    for d in DRUGS:
        got = 0
        while got < 50:
            p = profile(rng)
            if d in grade(p)["primary"]:
                p["target"] = d
                per.append(p)
                got += 1
    s["perdrug"] = per
    return s


def run_app(path, profiles):
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 600, "height": 1000}, reduced_motion="reduce")
        pg.goto("file://" + path)
        for p in profiles:
            pg.click("#startBtn")
            for scr, key in [("goal", "goal"), ("bmi", "bmiRange"), ("diabetes", "diabetesStatus"), ("delivery", "delivery")]:
                pg.click(f'[data-screen="{scr}"] [data-value="{p[key]}"]')
                pg.click(f'[data-screen="{scr}"] [data-continue]')
            for c in p["comorbidities"]:
                pg.click(f'[data-screen="comorbidities"] [data-value="{c}"]')
            pg.click('[data-screen="comorbidities"] [data-continue]')
            pg.click('[data-screen="review"] [data-continue]')
            names = pg.eval_on_selector_all('[data-screen="results"] .result-name', "e => e.map(x => x.textContent.trim())")
            fallback = pg.eval_on_selector("#resultFallbackBanner", "e => !e.hidden")
            out.append(dict(ranked=[ALIAS.get(n, n) for n in names], fallback=fallback))
            pg.click("#startOverBtn")
        b.close()
    return out


def score(p, app):
    g = grade(p)
    top = app["ranked"][0] if app["ranked"] else None
    if g["edge"]:
        res = "edge_flagged" if app["fallback"] else "edge_confident_pick"
    elif app["fallback"]:
        res = "mismatch"  # app said "no strong match" although an on-label option exists
    elif top in g["primary"]:
        res = "exact"
    elif top in g["acceptable"]:
        res = "acceptable"
    else:
        res = "mismatch"
    return g, top, res


if __name__ == "__main__":
    app_path, label, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outdir, exist_ok=True)
    allres = {}
    for name, profs in suites().items():
        apps = run_app(app_path, profs)
        rows = []
        for i, (p, a) in enumerate(zip(profs, apps), 1):
            g, top, res = score(p, a)
            rows.append(dict(case=i, target=p.get("target", ""), goal=p["goal"], bmi=p["bmiRange"], dm=p["diabetesStatus"],
                             delivery=p["delivery"], comorbidities="+".join(p["comorbidities"]), branch=g["branch"],
                             grader_primary="|".join(sorted(g["primary"])), grader_acceptable="|".join(sorted(g["acceptable"])),
                             app_top=top, app_ranked="|".join(a["ranked"]), app_fallback=a["fallback"], result=res))
        with open(f"{outdir}/{label}_{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        allres[name] = rows
    json.dump(allres, open(f"{outdir}/{label}.json", "w"), indent=1)
    for name, rows in allres.items():
        c = {}
        for r in rows: c[r["result"]] = c.get(r["result"], 0) + 1
        print(label, name, len(rows), c)
