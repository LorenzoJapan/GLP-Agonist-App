# Independent Validation — 100-Case Test

This is a record of an independent accuracy check run against the app's matching algorithm (`scoreOption()` in `index.html`), first run 2026-08-21, re-run the same day after a fix to delivery-preference weighting, then re-run again on 2026-08-23 after adding oral semaglutide 25 mg ("Wegovy (pill)") to the catalog.

## Method

1. **100 random synthetic patient profiles** were generated (`goal`, `bmiRange`, `diabetesStatus`, `delivery`, `comorbidities`), each field drawn independently and uniformly at random (fixed seed `20260821` for reproducibility). Comorbidities were included independently at 22% probability each.
2. **An independent "ground truth" grader** was written from scratch directly against the source papers (Moiz et al., Ann Intern Med 2025; Yao et al., BMJ 2024; Rosen & Ingelfinger, NEJM 2026; and, as of the Round 3 update, Wharton et al. for the OASIS 4 Study Group, NEJM 2025) — *without* reading or reusing the app's own `scoreOption()` logic — to avoid a tautological self-check. It uses a fixed priority cascade (ASCVD → sleep apnea → CKD+T2D → MASLD → T2D → weight-loss goal) rather than cumulative scoring, and returns both a single "primary" pick and a set of "acceptable" alternates for genuine ties (e.g. no head-to-head weight-loss RCTs exist between Wegovy and Zepbound).
3. **The actual, unmodified app** (`index.html`) was driven through all 100 profiles with Playwright — real clicks through the real UI, not a re-implementation — and its top-ranked ("Best match") result was recorded for each case.
4. Each case was scored `exact` (app's top pick == grader's primary), `acceptable` (app's top pick is in the grader's acceptable set but isn't the primary), `mismatch` (app's top pick isn't evidence-supported at all), or `edge_case` (no catalog drug is well-supported by the evidence for that exact combination — this happens because no oral GLP-1 is FDA-approved for weight management, only for diabetes).

## Round 1 result (before fix)

| Metric | Value |
|---|---|
| Exact match | 80 (80%) |
| Acceptable alternate | 4 |
| Mismatch | 13 |
| No valid answer exists (edge case) | 3 |
| **Evidence-consistent (exact + acceptable)** | **84%** |

13 mismatches broke down into: 5 cases where a patient explicitly requesting the oral option (Rybelsus) was instead shown an injectable ranked first, because comorbidity bonuses (+3 each, stacking) outweighed the delivery-mismatch penalty (only −2 at the time); 3 more cases with the same underlying mechanism but without a delivery mismatch involved (an off-category drug's ungated comorbidity bonuses out-competing the correct in-category, delivery-matched drug); 3 cases from self-contradictory random test inputs (goal "diabetes management" paired with no actual diabetes diagnosis — not a combination a real clinician would pick); and 2 cases where the independent grader's simpler fixed-priority logic, not the app, was the actual limitation.

## Fix applied

In `scoreOption()`, the delivery-preference mismatch penalty was raised from `-2` to `-8`. `-8` was chosen as the smallest value that reliably outweighs the largest realistic stacked comorbidity-bonus total achievable in this catalog (BMI + two comorbidity bonuses + category approval ≈ 11 points), verified by testing penalty values from 2–12 against all 100 profiles — accuracy improves monotonically up to `-8` and then plateaus, with no case that was previously exact ever regressing at any tested value.

## Round 2 result (after fix)

| Metric | Value |
|---|---|
| Exact match | 85 (85%) |
| Acceptable alternate | 4 |
| Mismatch | 8 |
| No valid answer exists (edge case) | 3 |
| **Evidence-consistent (exact + acceptable)** | **89%** |

All 5 pure delivery-mismatch cases are resolved. The 8 remaining mismatches are exactly the cases that were never about delivery weighting:

**Contradictory random inputs (3 cases: #9, #10, #29).** The generator picks `goal` and `diabetesStatus` independently, so it occasionally produced "goal: diabetes management" paired with "diabetes status: none" — a combination a real clinician wouldn't select. In these cases the app's behavior (surfacing Wegovy/Zepbound on the strength of independently-indicated comorbidities like ASCVD/OSA/MASLD, which don't require a diabetes diagnosis) is defensible; the grader's strict goal-gating just filters those drugs out.

**Off-category comorbidity bonuses vs. the correct in-category, delivery-matched drug (3 cases: #57, #83, #100).** Even with delivery matching, Wegovy's ASCVD bonus is ungated by diabetes status (SELECT wasn't diabetes-specific) while the diabetes-category ASCVD bonus is deliberately gated to type 2 only (SUSTAIN-6/SOUL were T2D-specific) — so in prediabetes patients with ASCVD or MASLD, Wegovy's bonuses can still out-stack a diabetes-specific pick. This is a smaller-magnitude version of the same underlying issue (comorbidity bonuses not gated by category/goal alignment) and would need a category/goal-alignment weighting change, not a delivery-penalty change, to resolve — left as-is per the current fix's scope.

**Cases where the independent grader was the limiting factor, not the app (2 cases: #43, #45).** In #43, the patient's stated goal is weight-loss only but the diabetes-status field says type 2 — the app reasonably surfaces the diabetes-optimized option (Mounjaro) given the real diagnosis; the grader never considers that branch because it gates strictly on the stated goal. In #45, the patient has both sleep apnea and CKD-with-T2D simultaneously; the grader's single-priority cascade stops at the first match (sleep apnea → Zepbound) and never weighs the co-occurring CKD/T2D indication (FLOW trial, Ozempic-specific), while the app correctly weighs both.

## The 3 edge cases (Round 2)

#17, #47, #99: oral delivery requested for a pure weight-loss goal. No oral GLP-1 was FDA-approved for weight management at the time (Rybelsus is diabetes-only), so there was no genuinely correct answer to check the app against. The app showed its best available option rather than an empty screen, which was reasonable UX, but a provider needed to be aware this combination had no on-label oral answer. **This is the gap oral Wegovy closes — see Round 3.**

## Catalog update: oral Wegovy ("Wegovy (pill)")

On 2026-08-23, once-daily oral semaglutide 25 mg — brand name Wegovy, an oral tablet distinct from the existing once-weekly Wegovy injection — was added to the catalog as `wegovy-oral`. It is FDA-approved for chronic weight management and, per FDA labeling and the manufacturer's approval announcement, carries the same cardiovascular-risk-reduction indication as injectable Wegovy (adults with established cardiovascular disease and overweight/obesity). The efficacy trial is OASIS 4 (Wharton et al., N Engl J Med 2025;393(11):1077-1087). It does not carry Wegovy/Zepbound's MASLD liver-fat-improvement evidence, so `liverBenefit` is `false` for this entry. The independent grader's `DRUGS` dict, ASCVD priority branch, and weight-loss-fallback priority branch were all updated to include it (see `validation/independent_grader.py`).

## Round 3 result (after adding oral Wegovy)

Re-running the grader alone (unchanged app) against the updated 100 profiles immediately resolved all 3 former edge cases to real candidates (an oral, weight-management-approved option now exists) but also surfaced 3 *new* mismatches (#11, #30, #81): profiles where a patient with type 2 diabetes, oral delivery preference, and a **pure weight-loss goal** tied 6-to-6 between Rybelsus (diabetes bonus) and the new Wegovy pill (weight-loss bonus), with the tie silently broken in Rybelsus's favor by catalog order — even though Rybelsus isn't approved for the goal the patient actually stated.

**Fix, attempt 1 (reverted):** added a flat `+1` "goal-exclusivity" bonus whenever `opt.category` matched a single (non-"both") stated goal. This fixed #11/#30/#81 but, tested against the full 100 cases before shipping, regressed 2 previously-exact cases (#25, #97): patients with CKD + type 2 diabetes whose goal was "weight-loss" only, where Ozempic's specific FLOW-trial CKD indication (a comorbidity-driven, category-crossing match) should outrank a generic weight-loss-category match, and the flat bonus was pushing Wegovy ahead of it on the tie.

**Fix, attempt 2 (shipped):** scoped the same `+1` bonus to `a.delivery === "oral"` only, since the oral/injectable split is the actual axis this conflict lives on — Rybelsus and Wegovy (pill) are the *only* two options that can tie head-to-head on goal alone, and that can only happen when oral delivery is requested. Re-tested against all 100 profiles: resolves #11/#30/#81 with zero regressions, including #25/#97.

| Metric | Value |
|---|---|
| Exact match | 88 (88%) |
| Acceptable alternate | 4 |
| Mismatch | 8 |
| No valid answer exists (edge case) | 0 |
| **Evidence-consistent (exact + acceptable)** | **92%** |

The 8 remaining mismatches are exactly the same 8 cases from Round 2 (#9, #10, #29, #43, #45, #57, #83, #100) — unrelated to the oral Wegovy addition, and already explained above (contradictory random test inputs, off-category comorbidity bonuses, and two cases where the independent grader's simpler fixed-priority logic is the limiting factor rather than the app). No new mismatches remain after the scoped fix.

## Gap found: no BMI floor on weight-management recommendations

On 2026-08-23, prompted by a direct question ("does the app recommend GLP treatment if a patient is not at least overweight, with no other medical conditions?"), a real gap was found and confirmed by testing the live app: a profile with goal = weight-loss, BMI under 25, no diabetes, and no comorbidities was still shown Wegovy, Zepbound, and Wegovy (pill) as top matches, each labeled "Approved for chronic weight management."

FDA labeling for all three weight-management-indicated options requires BMI ≥30, or BMI ≥27 plus at least one weight-related comorbidity (hypertension, dyslipidemia, type 2 diabetes, obstructive sleep apnea, or established cardiovascular disease) — not simply a stated wish to lose weight. `scoreOption()` used BMI only as a scoring bonus (extra points at higher ranges) with no floor, so a stated weight-loss goal alone was enough to trigger the base "approved" bonus and reason chip regardless of actual BMI.

## Round 4 result (after adding the BMI eligibility gate)

**Fix:** weight-loss-category options now require `weightMgmtBmiQualifies` to be true before scoring at all: BMI 30–34.9 or 35+ always qualifies; BMI 25–29.9 qualifies only alongside a weight-related comorbidity or a type 2 diabetes diagnosis (reusing the same proxy signal the existing 25–29.9 scoring bonus already used); BMI "not yet calculated" isn't gated either way, since it rules nothing in or out; BMI under 25 never qualifies, regardless of goal or comorbidities. The gate applies uniformly across all three ways a weight-loss-category option can otherwise score (stated goal, or a qualifying cardiovascular/sleep-apnea/MASLD comorbidity), since the underlying trials for all of those indications were themselves conducted in overweight/obese populations. The same gate was added to the independent grader's `weight_mgmt_eligible` for a fair comparison. A first version of the fix left the `reasons` array unchanged when the gate zeroed the score, which meant a fallback-state card could still display "Approved for chronic weight management" — caught via screenshot review and fixed by clearing `reasons` alongside `score` in both the weight-loss and (for consistency) diabetes gates.

| Metric | Value |
|---|---|
| Exact match | 87 (87%) |
| Acceptable alternate | 3 |
| Mismatch | 7 |
| No valid answer exists (edge case) | 3 |
| **Evidence-consistent (exact + acceptable)** | **90%** |

The headline percentage moved down slightly (88%→87% exact, 92%→90% evidence-consistent), and that's expected, not a regression: 3 profiles (#4, #34, #62 — all BMI-under-25, weight-loss-goal, no-diabetes) were previously being silently credited as correct by both the app *and* the ungated grader, when neither actually had a BMI-eligible answer. They're now correctly bucketed as edge cases — a genuine "no GLP-1 is FDA-indicated for this patient" answer, which the app surfaces via its fallback banner rather than a confident pick. One of the fix's side effects was also a net *improvement*: profile #100, a previously-documented Round 2/3 mismatch (Wegovy's off-category comorbidity bonus out-competing a diabetes-specific pick in a prediabetic patient), is now exact — the BMI gate also correctly excludes Wegovy's MASLD-driven bonus for that patient's under-25 BMI, since the trial evidence behind that bonus was likewise established in an overweight/obese population.

The 7 remaining mismatches are unchanged from Round 3 minus #100 (#9, #10, #29, #43, #45, #57, #83) and are the same previously-documented, unrelated categories (contradictory synthetic inputs, off-category CV bonus in prediabetes+ASCVD at a BMI that does clear the gate, and independent-grader limitations).

## Per-drug stratified test finds a real gap: Ozempic recall

On 2026-08-23, a second test design was run alongside the standing 100-case suite: instead of sampling patients uniformly at random, 50 patients were sampled *per drug* (300 total) via rejection sampling against the independent grader — each profile kept only if that specific drug came out as the grader's primary answer for it. This asks a sharper question than the uniform suite: *of patients who should be pointed to Drug X specifically, how often does the app actually surface it?*

Five of six drugs scored 96–98% recall. **Ozempic scored 64%** (32/50, 13 mismatches). Every mismatch shared the same shape: goal = "diabetes" (not weight-loss/both), diabetes status = prediabetes (occasionally none), plus a comorbidity like ASCVD, OSA, or MASLD. In each case a weight-loss-category option (Wegovy/Zepbound) scored the same or more than Ozempic through its own comorbidity-specific bonus (correctly ungated by diabetes status, since SELECT/SURMOUNT-OSA weren't diabetes-specific) while Ozempic's matching bonus was correctly gated to type 2 only (SUSTAIN-6/FLOW were T2D-specific) — leaving Ozempic with only a soft "goal says diabetes" + "prediabetes" signal, which frequently landed on the exact same point total as the off-category option, with ties then broken by catalog array order instead of by what the patient actually asked to manage. The same test also caught 2 smaller instances of the identical mechanism running in the opposite direction (Mounjaro losing a tie to Zepbound; a Rybelsus/Wegovy(pill) oral tie not covered by the earlier oral-tiebreaker fix's exact-goal-match conditions) and one clean scoring gap (Wegovy beating Mounjaro when goal is weight-loss-only but a type 2 diagnosis is present, with no comorbidities to tip it either way).

## Fix applied

Two additions to `scoreOption()`:

1. **A goal-alignment nudge for diabetes-category options** (`+2` when `opt.category === "diabetes" && a.goal === "diabetes"`, not delivery-scoped). This is deliberately asymmetric — there's no mirrored weight-loss-side version — because the independent grader never expects a weight-loss-category drug when goal is diabetes-only (that category is fully excluded from its candidate set in that case), so this nudge can only fix misalignment with the grader, never cause it. A first attempt at a *symmetric* version (mirrored weight-loss-side bonus) was tested and rejected: it reproduced the exact CKD-vs-Wegovy regression the original oral-tiebreaker fix (Round 3) had specifically been narrowed to avoid.
2. **Extended the existing oral Rybelsus/Wegovy(pill) tiebreaker** (Round 3) to also cover `goal === "both"`, not just exact "weight-loss"/"diabetes" — but only when diabetes status isn't confirmed type 2. A first version without that guard introduced a *new* regression (2 cases: goal "both" + confirmed type 2 + oral, where Rybelsus should win on diagnosis strength, matching the grader's own priority order) — caught by re-running the per-drug suite before shipping, not assumed safe from the injection-only test alone.

Both were validated with the same fast in-process score-extraction harness used for the original delivery-penalty sweep before touching the browser, then confirmed with full Playwright re-runs of all three suites (100-case, a fresh 50-case sample, and the 300-case per-drug set).

## Round 5 result (after the goal-alignment tiebreaker)

| Suite | Before | After |
|---|---|---|
| 100-case (exact / evidence-consistent) | 87% / 90% | **88% / 91%** |
| 50-case fresh sample (exact / evidence-consistent) | 90% / 90% | **94% / 94%** |
| Per-drug: Wegovy | 98% | 98% |
| Per-drug: Zepbound | 98% | 98% |
| Per-drug: Ozempic | 64% | **84%** |
| Per-drug: Mounjaro | 98% | **100%** |
| Per-drug: Rybelsus | 96% | 96% |
| Per-drug: Wegovy (pill) | 96% | **100%** |

Zero regressions across all three suites — every case that passed before still passes. Ozempic's recall improved from 64% to 84% (10 of 13 mismatches fixed); the remaining 3 (#115, #127, #128 in the per-drug set) are cases with a genuine multi-point scoring gap, not a tie, where a weight-loss-category option's *stacked* comorbidity bonuses (e.g. ASCVD + MASLD + CKD together) legitimately reflect strong trial evidence that a modest, safely-scoped nudge shouldn't override — left as a documented limitation rather than force-corrected, the same judgment call already applied to similar cases in Round 2/3. The one remaining Wegovy-target mismatch found by the per-drug test (Wegovy losing to Mounjaro when goal is weight-loss-only + type 2 diagnosis + no comorbidities) is the same asymmetry, left unfixed for the same reason: there's no safe way to add a mirrored weight-loss-side nudge without reproducing the CKD regression.

## Catalog update: Mounjaro cardiovascular-risk-reduction indication

On 2026-09-01, the FDA approved a new indication for Mounjaro (tirzepatide): to help lower cardiovascular risk in adults with type 2 diabetes and established atherosclerotic cardiovascular disease (ASCVD), based on SURPASS-CVOT (Nicholls et al., N Engl J Med 2025;393(24):2409-20) — a randomized, active-comparator trial of tirzepatide vs. dulaglutide (an already-CV-approved GLP-1) in 13,165 patients with type 2 diabetes and established ASCVD. Tirzepatide was noninferior to dulaglutide for the composite of cardiovascular death, MI, or stroke (HR 0.92, 95.3% CI 0.83-1.01; P=0.003 for noninferiority) but did not reach the trial's prespecified superiority threshold (P=0.09).

`mounjaro.cvBenefit` was flipped to `true` and its description updated. Because this is meaningfully different evidence from Wegovy's SELECT, Ozempic's SUSTAIN-6, and Rybelsus's SOUL trial — all placebo-controlled trials that reached statistical superiority, vs. Mounjaro's noninferiority-to-an-active-comparator result — a new `cvBenefitEstablished` flag was added to every catalog option (`true` for Wegovy/Ozempic/Rybelsus/Wegovy (pill), `false` for Mounjaro and Zepbound, which has no cardiovascular indication at all) so the cardiovascular scoring bonus can reflect that distinction (+3 for established/superiority evidence, +2 for noninferiority-only evidence) rather than treating every `cvBenefit: true` option as equally strong.

**Why this second change was needed:** simply flipping `cvBenefit` to `true` on its own caused a real, measurable side effect — Mounjaro's pre-existing "ranked most effective for A1c control" bonus (from the BMJ 2024 network meta-analysis, unrelated to cardiovascular evidence) combined with the new, equally-weighted CV bonus to let Mounjaro consistently outscore Ozempic by 1 point in type 2 diabetes + ASCVD cases — dropping Ozempic's per-drug recall from 84% to 70% in re-testing, even though every one of those cases remained evidence-consistent (Mounjaro is a legitimate alternate per the independent grader, just not graded as primary when Ozempic is also eligible, given the strength difference between the two trials). Rather than ship that side effect, the `cvBenefitEstablished` distinction was added so the score itself reflects the same evidentiary hierarchy already used to pick a "primary" in the independent grader, restoring the tie in Ozempic's favor while still surfacing Mounjaro as a close alternative. The independent grader (`validation/independent_grader.py`) was updated in parallel to add Mounjaro to its ASCVD+type2 candidate set, with Ozempic preferred as primary and Mounjaro graded as an acceptable alternate for the same reason.

## Round 6 result (after the Mounjaro cardiovascular update)

| Suite | Before (Round 5) | After (Round 6) |
|---|---|---|
| 100-case (exact / evidence-consistent) | 88% / 91% | **88% / 91%** |
| 50-case fresh sample (exact / evidence-consistent) | 94% / 94% | **94% / 94%** |
| Per-drug: Ozempic | 84% | **84%** |
| Per-drug: Mounjaro | 100% | **100%** |
| Per-drug: all others | 96–100% | **96–100%** |

All three suites land at exact parity with Round 5 — zero regressions, and no new mismatches. Every Round 5 mismatch (the residual 3-case Ozempic stacked-comorbidity gap, the single Wegovy/Mounjaro weight-loss-goal asymmetry, and the 2 pre-existing "diabetes goal + no diabetes diagnosis + ASCVD" gaps) is unchanged, since none of them involve a confirmed type 2 diagnosis where Mounjaro's new CV bonus would even apply. The new indication is additive: type 2 diabetes + ASCVD patients now correctly see Mounjaro surfaced as a close, evidence-based alternative to Ozempic, verified visually via a Playwright screenshot of that exact profile.

**Correction (label language):** the app's description text for this update initially said Mounjaro's new indication was for adults with "established heart disease," copying the phrasing already used for Ozempic and Rybelsus. Lilly's own release states the approved population more broadly: adults with type 2 diabetes "at high risk" for cardiovascular events, not only those with diagnosed ASCVD — SURPASS-CVOT's own enrollment criterion. The description was corrected to match the label. This app's only cardiovascular-related data point is the ASCVD checkbox (explicitly "established atherosclerotic cardiovascular disease" in the UI), a strict subset of "high risk" — so the app's scoring is still correct wherever it fires (an ASCVD patient is always covered by Mounjaro's label) but won't surface Mounjaro's CV benefit for a high-risk-but-no-diagnosed-ASCVD patient, since the app has no field to capture that case. This is the same conservative gate already used for Ozempic, Wegovy, and Rybelsus, whose own labels do specifically require established disease — Mounjaro is simply the one option whose real label is broader than what this app's comorbidity list can express, left as a known scope limitation rather than an error.

## Files (per-drug test)

The 300-case per-drug stratified test lives outside the shipped repo, in `per_drug_test_50/` (a scratch/audit directory, not a repo test the app ships with): `generate_per_drug.py` (rejection sampling against the imported grader), `run_app_test_per_drug.js` (Playwright), `compare_per_drug.py` (scoring), and `per_drug_full_results.csv` (all 300 cases).

## Files

- `validation/generate_profiles.py` — generates the 100 random profiles
- `validation/independent_grader.py` — the from-scratch evidence-based grader
- `validation/run_app_test.js` — Playwright script driving the real app UI
- `validation/compare.py` — merges and scores the comparison

(The `validation/` scripts are provided for transparency and reproducibility; they are not part of the shipped app.)

## Catalog update: November 2026 US label changes (not yet re-validated)

On 2026-11-19 the catalog was updated to current US FDA labeling:

- **Rybelsus → Ozempic (pill).** The FDA approved "Ozempic tablets" as the name for the 1.5/4/9 mg oral semaglutide formulation (US launch May 2026). The catalog entry id changed from `rybelsus` to `ozempic-oral`, the brand to "Ozempic (pill)", and dosing to 1.5 → 4 → (optional) 9 mg, with a note that it is not interchangeable mg-for-mg with the older 3/7/14 mg tablets. Indications (type 2 diabetes; MACE reduction in high-risk type 2 diabetes) and scoring are unchanged.
- **Wegovy injection.** Added the accelerated approval for noncirrhotic MASH with F2–F3 fibrosis (ESSENCE, August 2025) to the description and the MASLD reason chip, and the Wegovy HD 7.2 mg option (March 2026) to dosing. Scoring is unchanged: Wegovy and Zepbound still receive the same MASLD bonus, even though only Wegovy's is an approval. The app collects MASLD, not MASH or fibrosis stage.
- **Foundayo (orforglipron), new `foundayo` entry.** Approved April 2026 for chronic weight management only (the US label, revised 7/2026, does not include type 2 diabetes). Scored as an oral weight-loss-category option with no CV, sleep-apnea, kidney, or liver bonus.
- The Wegovy (pill) reason chip "The only oral GLP-1 option approved for weight management" was removed because it is no longer true.

Spot check: five profiles were driven through the real UI with Playwright, with no console errors. A profile that does not involve an oral weight-loss pick (type 2 diabetes + ASCVD + CKD, injection) ranks identically before and after. **Behavior change to expect in re-validation:** for oral weight-loss patients without ASCVD, Wegovy (pill) and Foundayo tie on points, and catalog order puts Wegovy (pill) first. No head-to-head trial exists, so the grader should treat Foundayo as an acceptable alternate. With ASCVD, Wegovy (pill) wins on its CV indication. `validation/independent_grader.py` needs the `rybelsus` → `ozempic-oral` rename and a Foundayo entry before the 100-case, 50-case and per-drug suites are re-run.

## Round 7 (2026-11-20): rebuilt grader, current app, strict FDA-label scoring

**Method.** The original `validation/` scripts were not available in this session, so the method above was rebuilt from scratch:
- 100 uniform random profiles (same field distributions, 22% per comorbidity), a fresh 50-case sample, and a 350-case per-drug stratified set (50 per drug, now 7 drugs including Foundayo and the Ozempic pill).
- A new independent grader (`validation/round7/independent_grader.py`), written from current US labels and the trial literature rather than from `scoreOption()`. It uses the same kind of priority cascade (ASCVD → OSA → CKD+T2D → MASLD → T2D → weight goal) and returns a primary set, an acceptable set, or "no on-label option".
- The real app driven through its UI with Playwright (`validation/round7/run_suites.py`).
- The uploaded round-6 app run on the identical 500 profiles as a baseline.

The rebuilt grader is **not** the round 1–6 grader, so its numbers are not a continuation of the series above. It scores every case in two modes:
- **Strict (FDA label):** diabetes-category drugs (Ozempic, Mounjaro, Ozempic pill) are on-label only with a type 2 diabetes diagnosis, and SURMOUNT-5 (tirzepatide superior to semaglutide head-to-head) makes Zepbound the primary weight-loss injection, with Wegovy acceptable.
- **Compatibility:** reproduces the round 1–6 conventions. A stated diabetes goal makes diabetes drugs eligible without a diagnosis, and Wegovy and Zepbound are tied.

Three grader rules were adjusted after the first run, each for a stated clinical reason and disclosed here:
1. In the OSA branch, Mounjaro is acceptable for type 2 patients (same molecule as Zepbound).
2. Compatibility mode applies the round 1–6 Wegovy/Zepbound tie.
3. The tirzepatide A1c ranking (Yao, BMJ 2024) applies only to diagnosed type 2 diabetes.

"Correct behavior" below counts exact + acceptable picks plus no-on-label cases where the app correctly showed its "no strong match" banner.

| Suite | Strict exact | Strict evidence-consistent | Strict correct behavior | Compat exact | Compat correct behavior |
|---|---|---|---|---|---|
| 100-case | 46% | 60% | 65% | 71% | 86% |
| 50-case fresh | 48% | 58% | 62% | 82% | 96% |

Per-drug recall (strict, % ranked first / % evidence-consistent): Wegovy 80/80, Zepbound 32/94, Wegovy (pill) 92/92, Foundayo 100/100*, Ozempic 80/100, Mounjaro 100/100, Ozempic (pill) 100/100.
*Foundayo's 100% means the app's pick for those patients (always the Wegovy pill) is co-primary. **The app never ranks Foundayo first in any of the 500 cases.**

**This week's changes moved no recommendation.** Top picks are identical between the round-6 app and the current app in all 500 cases. The only ranking change is Foundayo appearing as an alternate in oral cases.

### Findings, in priority order

1. **Diabetes drugs are recommended without a type 2 diabetes diagnosis (biggest gap; label issue).** 26 of 29 strict "no on-label option" cases and all 6 strict mismatches in the 100-case suite are prediabetes, or a "diabetes management" goal with diabetes status "No", where the app ranks Ozempic, Mounjaro or the Ozempic pill first with a "Best match" badge. No GLP-1 is FDA-labeled for prediabetes. Cause: the `diabetesIndicated` gate accepts `goal === "diabetes" || goal === "both" || diabetesStatus === "prediabetes"`.
2. **CKD and MASLD count as "weight-related comorbidities" for BMI 25–29.9.** The labels list hypertension, dyslipidemia, type 2 diabetes, OSA and CVD. This affected 3 of 100 cases, which got a confident Wegovy or Wegovy-pill pick at BMI 25–29.9 with CKD as the only comorbidity.
3. **Ties are broken by catalog order.** Wegovy is listed before Zepbound, and the Wegovy pill before Foundayo, so tied scores resolve to the earlier entry. Zepbound is ranked first for only 32% of patients whose evidence-preferred drug it is (SURMOUNT-5), although it remains evidence-consistent in 94%. Foundayo is never ranked first.
4. **Diagnosis versus stated goal when both are present.** For goal "both" + type 2 diabetes + ASCVD, the app ranks Wegovy first, while the grader prefers Ozempic (CV benefit established in T2D, diagnosis-first). Both are acceptable. This is a judgment call, not an error.
5. **MASLD without a weight goal.** With a diabetes-only goal and prediabetes, MASLD alone can still surface Wegovy. Wegovy's liver approval is for biopsy- or noninvasively-confirmed MASH F2–F3, which the app does not collect.

### What-if: fixes 1 and 2 applied to a scratch copy (not shipped)

Changing `diabetesIndicated` to `diabetesStatus === "type2"`, and limiting the BMI 25–29.9 comorbidity proxy to the five labeled conditions:

| Suite | Strict correct behavior: current → with fixes | Strict mismatches | Confident pick with no on-label option |
|---|---|---|---|
| 100-case | 65% → **99%** | 6 → 0 | 29 → 1 |
| 50-case fresh | 62% → **96%** | 3 → 0 | 16 → 2 |

Per-drug evidence-consistent becomes 100% for all seven drugs. Under compatibility (round 1–6) conventions these fixes lower the score (100-case correct behavior 86% → 82%). That is expected: those conventions treat a stated diabetes goal as sufficient, which the FDA labels do not.

Files (kept separate from the round 1–6 scripts in `validation/`): `validation/round7/independent_grader.py`, `validation/round7/run_suites.py`, `validation/round7/regrade.py`, and `validation/round7/results/*.csv` (every case, with grader sets and the app's full ranking).

## Round 7b (2026-11-20): fixes applied and re-validated

All five round 7 findings were fixed in `scoreOption()` and the intake. The matching logic is otherwise unchanged.

1. **Diabetes drugs require a type 2 diagnosis.** `diabetesIndicated` is now `diabetesStatus === "type2"`. A prediabetes patient, or a diabetes goal without a diagnosis, no longer gets a diabetes-only drug as "Best match".
2. **BMI 25–29.9 qualifies only with a labeled weight-related condition** (hypertension, dyslipidemia, type 2 diabetes, OSA, ASCVD). CKD and MASLD no longer qualify on their own. Zepbound's OSA route also now requires BMI ≥30 or "not yet calculated", matching its label.
3. **Ties are broken on evidence, not list order.**
   - Zepbound gets +1 for weight-loss goals (new `weightHeadToHeadWin` flag, SURMOUNT-5, with a reason chip and a sixth reference). It is scoped to patients without type 2 diabetes (the trial population) and without ASCVD, where SELECT outcomes evidence outranks a difference in weight loss.
   - The MASLD bonus is +3 for an FDA approval (Wegovy, new `liverApproved` flag) and +1 for phase 2 evidence (Zepbound).
   - Options with equal scores are labeled "Equivalent option" instead of "Close alternative". This applies, for example, to Foundayo and the Wegovy pill, which have no head-to-head trial.
4. **Diagnosis first for goal "both".** Diabetes-category options get +1 when the goal is "both" and type 2 diabetes is confirmed.
5. **MASLD alone no longer makes a weight-management drug indicated** without a weight goal. Wegovy's liver label is for confirmed MASH F2–F3, which the app does not collect.
6. **Intake note.** The diabetes screen now shows a note when the goal includes diabetes but the answer is "No" or "Prediabetes", explaining that diabetes-indicated options need a type 2 diagnosis.

One regression was caught and fixed before shipping. The first version of the SURMOUNT-5 bonus tipped ASCVD + OSA patients from Wegovy to Zepbound (Wegovy per-drug evidence-consistent fell to 90%). Excluding ASCVD patients from that bonus restored 100%.

### Results (same rebuilt grader and the same 500 profiles as round 7)

| | Round 7 (before fixes) | Round 7b (after fixes) |
|---|---|---|
| 100-case strict correct behavior | 65% | **100%** |
| 100-case strict exact / evidence-consistent | 46% / 60% | 62% / 66% (the other 34% are no-on-label cases, all correctly flagged) |
| 100-case mismatches | 6 | **0** |
| 100-case confident pick with no on-label option | 29 | **0** |
| 50-case strict correct behavior | 62% | **100%** |
| Per-drug evidence-consistent (all 7 drugs) | 80–100% | **100%** |
| Per-drug recall: Wegovy / Zepbound / Wegovy pill / Ozempic | 80 / 32 / 92 / 80% | **100 / 82 / 100 / 94%** |

The remaining non-exact per-drug cases are all graded acceptable (on-label, evidence-supported), not wrong:
- **Zepbound (9 cases), all with type 2 diabetes.** In 7, the goal is weight loss and the app ranks Wegovy (5) or Mounjaro (2) first. The rebuilt grader applies SURMOUNT-5 here too, but the trial excluded type 2 diabetes, so the app deliberately does not. In 2, the goal is diabetes management with OSA, and the app ranks Mounjaro (the same molecule, tirzepatide) first.
- **Ozempic (3 cases):** goal "both" + type 2 diabetes + ASCVD + MASLD, where Wegovy's added MASH approval tips the score.

Under the round 1–6 conventions (compatibility mode), scores fall (100-case evidence-consistent 81% → 66%). That is expected and intended: those conventions count diabetes drugs for prediabetes, which the FDA labels do not. Results for every case are in `validation/round7/results/fixed_*.csv`.

## Round 7c (2026-11-20): MASLD and MASH split

The app collected only "MASLD", but Wegovy's liver approval is for confirmed noncirrhotic MASH with F2–F3 fibrosis. Treating any MASLD as if it carried that approval caused the two residual issues from round 7b:
- Goal "both" + type 2 diabetes + ASCVD + MASLD ranked Wegovy above Ozempic.
- MASLD could weigh in for a patient without a weight indication.

**Changes**
- **Intake.** A new comorbidity row, "MASH with F2–F3 fibrosis (confirmed by biopsy or noninvasive tests, no cirrhosis)", sits under "MASLD (steatotic liver disease)".
- **Scoring.**
  - Confirmed MASH F2–F3 earns Wegovy injection's approval bonus (+3, chip "Approved for MASH…").
  - MASLD without confirmed MASH earns a +1 trial-evidence bonus for any `liverBenefit` option (chip "Trial evidence shows improvement in liver fat and fibrosis").
  - Confirmed MASH F2–F3 makes Wegovy on-label on its own, regardless of BMI or weight goal, as the label has no such requirement. In that case the card shows only the MASH indication, with no weight-management claim.
- **Diagnosis nudge.** The goal "both" + confirmed type 2 diabetes nudge is now +2 (was +1). Otherwise the MASLD trial bonus would leave Wegovy and Ozempic tied, broken by catalog order.
- **Validation inputs.** The grader and generator were updated for the new input. MASH is drawn last at 10% prevalence, so all other fields of the round 7/7b profiles are unchanged. The MASLD-only grader branch was replaced by a MASH branch.

**Results (strict FDA labeling)**

| | Round 7b | Round 7c |
|---|---|---|
| 100-case correct behavior | 100% | **100%** (0 mismatches, 0 confident picks without an on-label option) |
| 50-case correct behavior | 100% | **100%** |
| Per-drug recall: Ozempic | 94% | **100%** |
| Per-drug recall: Wegovy / Zepbound | 100 / 82% | 96 / 84% |
| Per-drug evidence-consistent | 100% all drugs | 100% for six drugs; Zepbound 98% |

**The one remaining per-drug mismatch is a grader limitation, not an app error.** The patient has type 2 diabetes, a diabetes goal, OSA, MASLD and CKD. The grader's single-priority cascade stops at OSA and expects Zepbound. The app ranks Ozempic, which is FDA-labeled for CKD in type 2 diabetes (FLOW). This is the same limitation documented for case #45 in round 2.

The two non-exact Wegovy cases are type 2 patients with a diabetes goal and MASH, where the app ranks Mounjaro first and Wegovy third. Both are graded acceptable.

### Round 7c follow-up: MASLD made non-scoring

No GLP-1 is FDA-labeled for MASLD (steatosis without confirmed MASH). The only GLP-1 liver indication is Wegovy injection for noncirrhotic MASH with F2–F3 fibrosis, and the only other approved MASH drug, resmetirom, is not a GLP-1. MASLD therefore no longer affects scoring.
- When MASLD is checked without the MASH row, the comorbidity screen shows a note: "MASLD alone doesn't change the ranking. Consider FIB‑4: confirmed MASH with F2–F3 fibrosis makes Wegovy on-label." The note hides once MASH is checked.
- Confirmed MASH keeps its scoring: +3 approval for Wegovy injection, +1 trial evidence for other `liverBenefit` options.
- The note was first placed on the results screen. There it pushed the heaviest profile 93px past the screen, so it was moved to the intake, where the clinician can act on it directly.

Final run on the shipped file (same 500 profiles):
- **Random suites:** 100% correct behavior in both the 100-case and 50-case suites (0 mismatches, 0 confident picks without an on-label option).
- **Per-drug:** 100% evidence-consistent for six drugs; Zepbound 98% (the documented grader-cascade case).
- **Top picks:** no top pick changed versus the scoring version of 7c. Once the +2 diagnosis nudge was in place, the MASLD trial bonus was never decisive.

## Round 7d (2026-11-20): regression check after the interface update

**What changed.** Interface only; no change to `scoreOption()`, the catalog, or `renderResults()` (verified by diffing those blocks against round 7c).
- The in-app references sheet grew from 6 to 24 entries: ESSENCE, ATTAIN-1, ATTAIN-2, SOUL, STEP UP, STEP UP T2D, FDA approval letters for Foundayo and the Ozempic pill, Novo Nordisk releases for the Wegovy MASH approval and Wegovy HD, and the landmark trials SELECT, SUSTAIN-6, FLOW, SURMOUNT-OSA, SYNERGY-NASH, STEP 1, SURMOUNT-1 and SURPASS-2.
- The "Disclaimer and references" link moved from the results screen to the intro screen, beside a new About sheet (developer and copyright).
- The intro screen was compacted on short viewports so it does not scroll.

**Method.** The unchanged round 7 scripts (`validation/round7/run_suites.py`, `independent_grader.py`, `regrade.py`) were run against the new `index.html` and, as a baseline, the round 7c file, on the same 500 profiles through the real UI with Playwright.

**Results (strict FDA labeling).** Identical to round 7c. Rankings and the "no strong match" banner state matched in all 500 of 500 cases.

| Suite | Exact | Evidence-consistent | Mismatches | No-on-label cases flagged | Correct behavior |
|---|---|---|---|---|---|
| 100-case | 64% | 67% | 0 | 33 of 33 | **100%** |
| 50-case | 66% | 70% | 0 | 15 of 15 | **100%** |

Per-drug (350 cases), recall / evidence-consistent: Wegovy 96/100%, Zepbound 84/98%, Wegovy (pill) 100/100%, Foundayo 100/100%, Ozempic 100/100%, Mounjaro 100/100%, Ozempic (pill) 100/100%.

The single per-drug mismatch is the documented round 7c grader-cascade case (type 2 diabetes, diabetes goal, OSA + MASLD + CKD: the grader stops at OSA and expects Zepbound; the app ranks Ozempic, FDA-labeled for CKD in type 2 diabetes via FLOW).

Results for every case: `validation/round7/results/round7d_*.csv` and `round7d.json`.

## Catalog update: Ozempic pill 25 mg (2026-12-08)

On 2026-12-02 the FDA approved a 25 mg strength of the Ozempic pill (oral semaglutide) for adults with type 2 diabetes. It is the highest tablet strength, added to the 1.5, 4 and 9 mg tablets, and US availability is expected in January 2027. The supporting trial is PIONEER PLUS (Aroda et al., Lancet 2023;402:693–704): 68 weeks, 1,606 adults with type 2 diabetes (A1c 8.0–10.5%, BMI ≥25) on one to three oral agents, comparing 14, 25 and 50 mg. At week 52 (primary, treatment-policy estimand), A1c fell 1.8 vs. 1.5 points with 25 vs. 14 mg (ETD −0.27, 95% CI −0.42 to −0.12) and weight fell 6.7 vs. 4.4 kg.

**What changed.** Text only. The `ozempic-oral` description and dosing now list the 25 mg tablet with its PIONEER PLUS A1c and weight results, and PIONEER PLUS is reference 25 in the app and README. The Ozempic pill was already scored for type 2 diabetes and for cardiovascular risk reduction (SOUL), so no scoring flag changed. A new strength adds no indication.

**Regression check.** `scoreOption()` is byte-identical to round 7d. Every possible intake (17,280 profiles: 3 goals × 5 BMI ranges × 3 diabetes answers × 3 delivery answers × 128 comorbidity sets) produced the same score and reason chips for all seven options in the old and new files. A Playwright run through the real UI (type 2 diabetes, oral) ranked the Ozempic pill first, showed the new dosing text and logged no console errors. The 100-, 50- and 350-case suites were not re-run, since no ranking can change.

## Round 8 (2026-12-08): re-validation after the Ozempic pill 25 mg update, plus an exhaustive sweep

**Method.**
- The unchanged round 7 scripts (`validation/round7/run_suites.py`, `independent_grader.py`, `regrade.py`) were run on the current `index.html` through the real UI with Playwright: the same 100-case, 50-case and 350-case per-drug profiles as rounds 7–7d.
- New in this round, `validation/exhaustive/` grades every possible intake (17,280 = 3 goals × 5 BMI ranges × 3 diabetes answers × 3 delivery answers × 128 comorbidity sets) with the same round 7 grader. `app_rank.js` loads `CATALOG` and `scoreOption()` unchanged from `index.html` and applies `renderResults()`'s ranking rule, and `grade_all.py` grades the results. `grade_all.py` also audits every reason chip on every card shown against the label conditions.

**Results: sampled suites (strict FDA labeling).** Identical to round 7d. Rankings and banner state matched in all 500 cases.

| Suite | Exact | Evidence-consistent | Mismatches | No-on-label cases flagged | Correct behavior |
|---|---|---|---|---|---|
| 100-case | 64% | 67% | 0 | 33 of 33 | **100%** |
| 50-case | 66% | 70% | 0 | 15 of 15 | **100%** |

Per-drug recall / evidence-consistent: Wegovy 96/100%, Zepbound 84/98%, Wegovy (pill) 100/100%, Foundayo 100/100%, Ozempic 100/100%, Mounjaro 100/100%, Ozempic (pill) 100/100%. The one mismatch is the documented grader-cascade case.

**Results: exhaustive sweep (17,280 intakes).**

| Bucket | Intakes |
|---|---|
| Exact | 13,856 (80.2%) |
| Acceptable | 896 (5.2%) |
| No on-label option, banner shown | 2,432 (14.1%) |
| No on-label option, confident pick | **0** |
| On-label option exists, banner shown | **0** |
| Mismatch | 96 (0.6%) |
| **Correct behavior** | **99.4%** |

- **All 96 mismatches have one shape, and the grader is the limiting factor.** Each is type 2 diabetes + diabetes goal + OSA + CKD at BMI ≥30 (injection or no preference). The grader stops at OSA and expects Zepbound. The app ranks Ozempic, which is FDA-labeled for CKD in type 2 diabetes (FLOW) and matches the stated diabetes goal. This is the same limitation as round 2 #45 and the round 7c per-drug case, at full-space scale.
- **No card is ever shown for an option that is off-label for the patient.** 2,144 alternate cards are in the other delivery form than requested (e.g. an injection under "Also consider" for a pill preference); none is ever the top pick.
- **Reason-chip audit: one real defect (832 intakes).** Zepbound's sleep-apnea bonus (+3) and its chip "Also approved for moderate-to-severe sleep apnea" are applied at BMI 25–29.9. The Zepbound OSA indication is for adults with obesity. Round 7b gated the OSA *eligibility* route on BMI ≥30, but not the scoring bonus or chip. In these cases Zepbound is still on-label through its weight-management indication, so no pick is off-label, but the chip makes a claim the label does not support and the +3 can lift Zepbound above Wegovy.
- **BMI bucket exposure.** 2,366 confident weight-management top picks rest on the 25–29.9 bucket counted as eligible with a weight-related condition. The labels require BMI ≥27 in that case, so a BMI 25–26.9 patient can receive a confident pick that is off-label. The app cannot tell these apart without a finer BMI input.

Files: `validation/round7/results/round8_*.csv`, `round8.json`; `validation/exhaustive/app_rank.js`, `grade_all.py`.

## Round 9 (2026-12-08): fixes from the round 8 sweep

**Changes to the app** (`scoreOption()` and the intake; the catalog is unchanged)
1. **Sleep-apnea bonus gated on obesity.** Zepbound's OSA bonus (+3) and its chip "Also approved for moderate-to-severe sleep apnea" now require BMI 30–34.9, 35+, or "not yet calculated", the same condition already used by the OSA eligibility route. Before, they applied at BMI 25–29.9.
2. **BMI 25–29.9 split at the label's 27 cutoff.** The BMI screen now offers 25–26.9 ("below the weight-management threshold") and 27–29.9. 27–29.9 qualifies for weight management only with hypertension, dyslipidemia, OSA, ASCVD or type 2 diabetes. 25–26.9 never qualifies. Confirmed MASH F2–F3 still makes Wegovy on-label at any BMI.
3. **Other-form alternates are tagged.** A card in a different form than the stated preference now reads "…, not the preferred form" (e.g. "semaglutide, weekly injection, not the preferred form"). Cards in the preferred form still read "as preferred"; with "No preference" there is no tag.
4. **Stale code comments corrected.** These cover the +2 diagnosis nudge, "Rybelsus" → "Ozempic pill", the MASLD note now living on the comorbidity screen, the type 2-only diabetes gate, and Foundayo in the BMI-gate comment.

**Changes to validation**
- `validation/round9/` holds copies of the round 7 scripts with two changes; the round 7 scripts are unchanged.
  - `independent_grader.py`: BMI 27–29.9 replaces the 25–29.9 rule. In the OSA branch, Ozempic is acceptable when CKD and type 2 diabetes co-occur (FLOW), fixing the documented cascade limitation (round 2 #45, round 7c, round 8's 96 cases).
  - `run_suites.py`: a profile drawn at 25–29.9 is split last into 25–26.9 (40%, its share of the range) or 27–29.9. The 100-case suite keeps every other field. The 50-case and per-drug suites use a shared random stream, so later profiles are resampled and those numbers are not directly comparable to round 8.
- `validation/exhaustive/` now enumerates 20,736 intakes (6 BMI options) and grades with the round 9 grader.

**Results (strict FDA labeling)**

| | Round 8 | Round 9 |
|---|---|---|
| Exhaustive: intakes | 17,280 | 20,736 |
| Exhaustive: correct behavior | 99.4% | **100%** |
| Exhaustive: mismatches | 96 | **0** |
| Exhaustive: confident pick with no on-label option | 0 | **0** |
| Exhaustive: reason-chip claim errors | 832 | **0** |
| Exhaustive: off-label cards shown | 0 | **0** |
| 100-case: exact / evidence-consistent / correct behavior | 64 / 67 / 100% | 62 / 65 / **100%** |
| 50-case: exact / evidence-consistent / correct behavior | 66 / 70 / 100% | 74 / 76 / **100%** |
| Per-drug evidence-consistent | 100% six drugs, Zepbound 98% | **100% all seven** |
| Per-drug recall (Wegovy / Zepbound; others 100%) | 96 / 84% | 90 / 80% |

- **100-case.** The 2-point drop in exact is the intended effect of fix 2. Cases #5 and #75 drew BMI 25–26.9 with prediabetes and now correctly show the "no strong match" banner instead of a Wegovy pick.
- **Per-drug recall.** Ranking the round 9 per-drug profiles with the round 8 app shows that only 2 of 350 top picks changed because of the fixes, both from fix 1: BMI 27–29.9 + type 2 diabetes + OSA, where Zepbound no longer gets the obesity-only OSA bonus and Wegovy or Mounjaro ranks first (graded acceptable). The rest of the recall change comes from resampled profiles. Every remaining non-exact per-drug case has type 2 diabetes and is graded acceptable, in the documented patterns: SURMOUNT-5 applied by the grader but not by the app in T2D; Mounjaro for an OSA or weight goal (same molecule as Zepbound); Ozempic over Wegovy in T2D + ASCVD (diagnosis first).
- **Other-form alternates.** 2,432 exhaustive intakes show one, now tagged; none is ever the top pick. UI top picks matched the in-process ranking in all 350 per-drug cases. No console errors.

Files: `validation/round9/results/round9_*.csv`, `round9.json`; `validation/exhaustive/all9.json` is regenerated by `app_rank.js`.

**Intake follow-up.** Choosing the goal "Type 2 diabetes management" or "Both weight loss and diabetes" now preselects "Yes, type 2 diabetes" on the diabetes screen. The clinician can still change it, and the type 2 diagnosis note appears if they pick "No" or "Prediabetes". Scoring is unchanged. The test suites click the diabetes answer explicitly, so a full re-run through the UI reproduced round 9 exactly: identical rankings, banner state and grades in all 500 cases.
