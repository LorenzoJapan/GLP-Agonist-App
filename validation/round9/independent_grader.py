"""Independent grader for GLP-1 Match (round 7 rebuild).

Written from FDA labeling and the trial literature, NOT from the app's
scoreOption(). Uses a fixed priority cascade and returns:
  primary    -- set of picks the evidence most directly supports (ties allowed)
  acceptable -- primary plus other on-label, evidence-supported alternates
  edge       -- True when no catalog drug is on-label for this patient

Label rules encoded (US labels current as of Nov 2026):
  Weight management (Wegovy, Zepbound, Wegovy pill, Foundayo):
    BMI >=30, or BMI >=27 with a weight-related comorbidity
    (hypertension, dyslipidemia, type 2 diabetes, OSA, CVD).
    Round 9: BMI 27-29.9 qualifies only with one of those; 25-26.9 never does.
    "Not yet calculated" is not ruled out.
  Diabetes drugs (Ozempic, Mounjaro, Ozempic pill): type 2 diabetes only.
    No GLP-1 is labeled for prediabetes.
  CV risk reduction: Wegovy (SELECT, superiority), Wegovy pill (same label),
    Ozempic (SUSTAIN-6) / Ozempic pill (SOUL) in T2D, Mounjaro (SURPASS-CVOT,
    noninferiority vs dulaglutide) in T2D -> acceptable, not primary.
  OSA: Zepbound, moderate-to-severe OSA with obesity (BMI >=30).
  CKD: Ozempic injection (FLOW) in T2D + CKD.
  MASH F2-F3 (round 7c input): Wegovy injection is on-label (ESSENCE,
    accelerated approval) with no BMI or weight-goal requirement.
  MASLD without confirmed MASH: trial evidence only; not decisive on its own.
  Glycemic efficacy: tirzepatide ranked top for A1c (Yao, BMJ 2024).
  Weight efficacy: tirzepatide > semaglutide head-to-head (SURMOUNT-5);
    no head-to-head between the two oral weight drugs -> co-primary.
"""

INJ, ORAL = "injection", "oral"
DRUGS = {
    "Wegovy":         dict(form=INJ,  cat="weight"),
    "Zepbound":       dict(form=INJ,  cat="weight"),
    "Wegovy (pill)":  dict(form=ORAL, cat="weight"),
    "Foundayo":       dict(form=ORAL, cat="weight"),
    "Ozempic":        dict(form=INJ,  cat="diabetes"),
    "Mounjaro":       dict(form=INJ,  cat="diabetes"),
    "Ozempic (pill)": dict(form=ORAL, cat="diabetes"),
}
WEIGHT_COMORB = {"bp", "cholesterol", "sleep-apnea", "cardiovascular"}


def grade(p, compat=False):
    """compat=True reproduces the round 1-6 grader's convention: a stated
    diabetes goal makes the diabetes-category drugs eligible even without a
    type 2 diagnosis. compat=False (default) follows the FDA label strictly."""
    goal, bmi, dm, deliv = p["goal"], p["bmiRange"], p["diabetesStatus"], p["delivery"]
    co = set(c for c in p["comorbidities"] if c != "none")
    t2d = dm == "type2" or (compat and goal in ("diabetes", "both") and dm != "none") or (compat and goal == "diabetes")
    wants_weight = goal in ("weight-loss", "both")
    wants_dm = goal in ("diabetes", "both")
    obese = bmi in ("30-34", "35plus", "unsure")
    weight_ok = obese or (bmi == "27-29" and (bool(co & WEIGHT_COMORB) or t2d))

    def deliv_ok(d):
        return deliv == "either" or DRUGS[d]["form"] == deliv

    elig = set()
    for d, info in DRUGS.items():
        if not deliv_ok(d):
            continue
        if info["cat"] == "diabetes" and t2d:
            elig.add(d)
        if info["cat"] == "weight" and weight_ok:
            cv_ind = "cardiovascular" in co and d in ("Wegovy", "Wegovy (pill)")
            osa_ind = "sleep-apnea" in co and d == "Zepbound" and obese
            if wants_weight or cv_ind or osa_ind:
                elig.add(d)

    mash = "mash" in co
    if mash and deliv_ok("Wegovy"):
        elig.add("Wegovy")

    if not elig:
        return dict(primary=set(), acceptable=set(), edge=True, branch="no on-label option")

    def pick(names):
        return set(n for n in names if n in elig)

    # 1. Established ASCVD
    if "cardiovascular" in co:
        cv = pick(["Wegovy", "Wegovy (pill)", "Ozempic", "Ozempic (pill)", "Mounjaro"])
        if cv:
            dm_sup = pick(["Ozempic", "Ozempic (pill)"])
            wt_cv = pick(["Wegovy", "Wegovy (pill)"])
            if t2d and wants_dm and dm_sup:
                prim = dm_sup
            elif wt_cv and (wants_weight or not t2d):
                prim = wt_cv
            else:
                prim = dm_sup or wt_cv or cv
            if "ckd" in co and t2d and "Ozempic" in prim:
                prim = {"Ozempic"}
            if mash and "Wegovy" in cv:  # Wegovy covers both the CV and MASH indications
                prim = prim | {"Wegovy"}
            return dict(primary=prim, acceptable=cv | prim, edge=False, branch="ASCVD")

    # 2. OSA with obesity
    if "sleep-apnea" in co and "Zepbound" in elig:
        acc = {"Zepbound"} | (elig if wants_weight else set())
        if t2d:  # same molecule (tirzepatide); OSA label is on Zepbound, but Mounjaro is a reasonable T2D alternate
            acc |= pick(["Mounjaro"])
        if "ckd" in co and t2d:  # round 9: Ozempic's FLOW CKD indication co-occurs; accept it instead of stopping at OSA
            acc |= pick(["Ozempic"])
        if mash:
            acc |= pick(["Wegovy"])
        return dict(primary={"Zepbound"}, acceptable=acc, edge=False, branch="OSA")

    # 3. CKD + T2D
    if "ckd" in co and t2d and "Ozempic" in elig:
        acc = {"Ozempic"} | pick(["Mounjaro"]) | (pick(["Wegovy", "Zepbound"]) if wants_weight else set()) | (pick(["Wegovy"]) if mash else set())
        return dict(primary={"Ozempic"}, acceptable=acc, edge=False, branch="CKD+T2D")

    # 4. Confirmed MASH F2-F3 -> Wegovy injection (on-label regardless of BMI/goal)
    if mash and "Wegovy" in elig:
        acc = {"Wegovy"} | (pick(["Zepbound"]) if wants_weight else set()) | (pick(["Mounjaro", "Ozempic", "Ozempic (pill)"]) if t2d else set())
        return dict(primary={"Wegovy"}, acceptable=acc, edge=False, branch="MASH")

    # 5. T2D with a diabetes goal
    if t2d and wants_dm:
        if dm == "type2":  # A1c ranking (Yao, BMJ 2024) is from T2D trials only
            prim = pick(["Mounjaro"]) or pick(["Ozempic"]) or pick(["Ozempic (pill)"])
        else:              # compat mode only: stated diabetes goal without a diagnosis
            prim = pick(["Ozempic", "Mounjaro"]) or pick(["Ozempic (pill)"])
        if deliv == ORAL:
            prim = pick(["Ozempic (pill)"])
        acc = pick(["Mounjaro", "Ozempic", "Ozempic (pill)"])
        if goal == "both":
            acc |= pick(["Zepbound", "Wegovy", "Wegovy (pill)", "Foundayo"])
        return dict(primary=prim, acceptable=acc | prim, edge=False, branch="T2D")

    # 6. Weight goal
    if wants_weight and elig & {d for d in DRUGS if DRUGS[d]["cat"] == "weight"}:
        if deliv == ORAL:
            prim = pick(["Wegovy (pill)", "Foundayo"])
        else:
            prim = pick(["Zepbound"]) or pick(["Wegovy"])
            if compat:  # rounds 1-6 treated Wegovy and Zepbound as tied (pre-SURMOUNT-5)
                prim = pick(["Zepbound", "Wegovy"]) if deliv == INJ else (prim | pick(["Wegovy"]))
        acc = pick(["Zepbound", "Wegovy", "Wegovy (pill)", "Foundayo"])
        if t2d:
            acc |= pick(["Mounjaro", "Ozempic", "Ozempic (pill)"])
        return dict(primary=prim, acceptable=acc, edge=False, branch="weight")

    # 7. On-label by diagnosis only, goal does not match (e.g. weight goal, BMI <25, T2D)
    return dict(primary=set(), acceptable=elig, edge=False, branch="diagnosis-only")
