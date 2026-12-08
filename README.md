# GLP-1 Match

A clinician-facing iOS-style tool that matches a patient's profile — treatment goal, BMI range, diabetes status, delivery preference, and comorbidities — against real GLP-1 receptor agonist indications and current trial evidence. Built as a single self-contained HTML file with no build step and no dependencies.

![GLP-1 Match results screen](docs/screenshot.png)

## What it does

The app walks through a five-step intake (goal, BMI range, diabetes status, delivery preference, comorbidities), then a review screen summarizing all five answers — tap any one to jump straight back and change it, without re-clicking through the whole flow — before scoring seven FDA-approved GLP-1 options — Wegovy, Zepbound, Ozempic, Mounjaro, the Ozempic pill (formerly Rybelsus), the oral Wegovy tablet, and Foundayo (orforglipron) — against the inputs. Each result surfaces the specific approved indications and trial findings behind the match (for example, semaglutide's cardiovascular-risk-reduction indication in ASCVD, or semaglutide's chronic-kidney-disease indication in type 2 diabetes), a relative "close alternative" indicator against the top pick, and a "Learn more" panel with typical dosing, common side effects, and contraindications for that option. A banner flags the rare combination where no option is a strong match, so a low-confidence result never looks identical to a confident one.

It is decision support only. It does not replace clinical judgment, contraindication and drug-interaction screening, or shared decision-making with the patient — the app says so on its intro and results screens. The intro screen links to the full disclaimer and numbered references to the trial literature, meta-analyses and FDA approval documents it draws on, and to an About sheet with developer and license information.

## Running it

There's nothing to install or build. Open `index.html` directly in a browser, or serve the folder with any static file server:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

On a phone-width viewport (iPhone 13 Pro Max class or narrower), the app fills the screen edge-to-edge using the device's own status bar and home indicator. On a wider viewport, it renders inside a decorative iPhone mockup for preview purposes.

## Live demo

If GitHub Pages is enabled for this repository (Settings → Pages → Source: GitHub Actions), the included workflow publishes `index.html` automatically on every push to `main`, at:

```
https://<your-username>.github.io/<repo-name>/
```

## Project structure

```
.
├── index.html              # the entire app — markup, styles, and logic in one file
├── design-tokens.css        # the app's design tokens, mirrored from index.html
├── VALIDATION.md            # independent accuracy checks, method + results for every round
├── validation/
│   ├── round7/              # round 7 grader, Playwright runner, regrader, and every case as CSV/JSON
│   ├── round9/              # round 9 copies (BMI 27 cutoff, OSA+CKD grader fix) and results
│   └── exhaustive/          # grades every possible intake (20,736) and audits every reason chip
├── docs/
│   └── screenshot.png       # image used in this README
└── .github/workflows/
    └── deploy-pages.yml     # GitHub Pages auto-deploy on push to main
```

## Evidence sources

The matching logic and indication text are grounded in these sources, alongside current FDA labeling:

1. Moiz A, Filion KB, Toutounchi H, Tsoukas MA, Yu OHY, Peters TM, et al. Efficacy and safety of glucagon-like peptide-1 receptor agonists for weight loss among adults without diabetes: a systematic review of randomized controlled trials. Ann Intern Med. 2025;178(2):199–217. doi:10.7326/ANNALS-24-01590
2. Yao H, Zhang A, Li D, Wu Y, Wang CZ, Wan JY, et al. Comparative effectiveness of GLP-1 receptor agonists on glycaemic control, body weight, and lipid profile for type 2 diabetes: systematic review and network meta-analysis. BMJ. 2024;384:e076410. doi:10.1136/bmj-2023-076410
3. Rosen CJ, Ingelfinger JR. GLP-1 receptor agonists. N Engl J Med. 2026;394(13):1313–24. doi:10.1056/NEJMra2500106
4. Wharton S, Lingvay I, Bogdanski P, Duque do Vale R, Jacob S, Karlsson T, et al; for the OASIS 4 Study Group. Oral semaglutide at a dose of 25 mg in adults with overweight or obesity. N Engl J Med. 2025;393(11):1077–87. doi:10.1056/NEJMoa2500969
5. Nicholls SJ, Pavo I, Bhatt DL, Buse JB, Del Prato S, Kahn SE, et al; for the SURPASS-CVOT Investigators. Cardiovascular outcomes with tirzepatide versus dulaglutide in type 2 diabetes. N Engl J Med. 2025;393(24):2409–20. doi:10.1056/NEJMoa2505928
6. Aronne LJ, Horn DB, le Roux CW, Ho W, Falcon BL, Gomez Valderas E, et al; for the SURMOUNT-5 Trial Investigators. Tirzepatide as compared with semaglutide for the treatment of obesity. N Engl J Med. 2025;393(1). doi:10.1056/NEJMoa2416394
7. Sanyal AJ, Newsome PN, Kliers I, Østergaard LH, Long MT, Kjær MS, et al; for the ESSENCE Study Group. Phase 3 trial of semaglutide in metabolic dysfunction–associated steatohepatitis. N Engl J Med. 2025;392(21):2089–99. doi:10.1056/NEJMoa2413258
8. Wharton S, Aronne LJ, Stefanski A, Alfaris NF, Ciudin A, Yokote K, et al; for the ATTAIN-1 Trial Investigators. Orforglipron, an oral small-molecule GLP-1 receptor agonist for obesity treatment. N Engl J Med. 2025;393(18):1796–806. doi:10.1056/NEJMoa2511774
9. Horn DB, Ryan DH, Giljanovic Kis S, Alves B, Mu Y, Kim SG, et al. Orforglipron, an oral small-molecule GLP-1 receptor agonist, for the treatment of obesity in people with type 2 diabetes (ATTAIN-2): a phase 3, double-blind, randomised, multicentre, placebo-controlled trial. Lancet. 2025;406(10522):2927–44. doi:10.1016/S0140-6736(25)02165-8
10. McGuire DK, Marx N, Mulvagh SL, Deanfield JE, Inzucchi SE, Pop-Busui R, et al; for the SOUL Study Group. Oral semaglutide and cardiovascular outcomes in high-risk type 2 diabetes. N Engl J Med. 2025;392(20):2001–12. doi:10.1056/NEJMoa2501006
11. Wharton S, Freitas P, Hjelmesæth J, Kabisch M, Kandler K, Lingvay I, et al; for the STEP UP trial group. Once-weekly semaglutide 7·2 mg in adults with obesity (STEP UP): a randomised, controlled, phase 3b trial. Lancet Diabetes Endocrinol. 2025;13(11):949–63. doi:10.1016/S2213-8587(25)00226-8
12. Lingvay I, Bergenheim SJ, Buse JB, Freitas P, Garvey WT, Harder-Lauridsen NM, et al; for the STEP UP T2D trial group. Once-weekly semaglutide 7·2 mg in adults with obesity and type 2 diabetes (STEP UP T2D): a randomised, controlled, phase 3b trial. Lancet Diabetes Endocrinol. 2025;13(11):935–48. doi:10.1016/S2213-8587(25)00225-6
13. US Food and Drug Administration. NDA 220934 approval letter: Foundayo (orforglipron) tablets. Silver Spring (MD): FDA; 2026 Apr 1. Available from: https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/220934Orig1s000ltr.pdf
14. US Food and Drug Administration. NDA 213051/S-030 supplement approval letter: Ozempic (semaglutide) tablets and Rybelsus (semaglutide) tablets. Silver Spring (MD): FDA; 2026. Available from: https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/213051Orig1s030ltr.pdf
15. Novo Nordisk Inc. Wegovy® approved by FDA for the treatment of adults with noncirrhotic MASH with moderate to advanced liver fibrosis [press release]. Plainsboro (NJ): Novo Nordisk; 2025 Aug 15. Available from: https://www.novonordisk-us.com/media/news-archive/news-details.html?id=916417
16. Novo Nordisk Inc. FDA approval of Wegovy® HD (semaglutide) injection 7.2 mg [press release]. Plainsboro (NJ): Novo Nordisk; 2026 Mar 19. Available from: https://www.novonordisk-us.com/media/news-archive/news-details.html?id=916517
17. Lincoff AM, Brown-Frandsen K, Colhoun HM, Deanfield J, Emerson SS, Esbjerg S, et al; for the SELECT Trial Investigators. Semaglutide and cardiovascular outcomes in obesity without diabetes. N Engl J Med. 2023;389(24):2221–32. doi:10.1056/NEJMoa2307563
18. Marso SP, Bain SC, Consoli A, Eliaschewitz FG, Jódar E, Leiter LA, et al; for the SUSTAIN-6 Investigators. Semaglutide and cardiovascular outcomes in patients with type 2 diabetes. N Engl J Med. 2016;375(19):1834–44. doi:10.1056/NEJMoa1607141
19. Perkovic V, Tuttle KR, Rossing P, Mahaffey KW, Mann JFE, Bakris G, et al; for the FLOW Trial Committees and Investigators. Effects of semaglutide on chronic kidney disease in patients with type 2 diabetes. N Engl J Med. 2024;391(2):109–21. doi:10.1056/NEJMoa2403347
20. Malhotra A, Grunstein RR, Fietze I, Weaver TE, Redline S, Azarbarzin A, et al; for the SURMOUNT-OSA Investigators. Tirzepatide for the treatment of obstructive sleep apnea and obesity. N Engl J Med. 2024;391(13):1193–205. doi:10.1056/NEJMoa2404881
21. Loomba R, Hartman ML, Lawitz EJ, Vuppalanchi R, Boursier J, Bugianesi E, et al; for the SYNERGY-NASH Investigators. Tirzepatide for metabolic dysfunction–associated steatohepatitis with liver fibrosis. N Engl J Med. 2024;391(4):299–310. doi:10.1056/NEJMoa2401943
22. Wilding JPH, Batterham RL, Calanna S, Davies M, Van Gaal LF, Lingvay I, et al; for the STEP 1 Study Group. Once-weekly semaglutide in adults with overweight or obesity. N Engl J Med. 2021;384(11):989–1002. doi:10.1056/NEJMoa2032183
23. Jastreboff AM, Aronne LJ, Ahmad NN, Wharton S, Connery L, Alves B, et al; for the SURMOUNT-1 Investigators. Tirzepatide once weekly for the treatment of obesity. N Engl J Med. 2022;387(3):205–16. doi:10.1056/NEJMoa2206038
24. Frías JP, Davies MJ, Rosenstock J, Pérez Manghi FC, Fernández Landó L, Bergman BK, et al; for the SURPASS-2 Investigators. Tirzepatide versus semaglutide once weekly in patients with type 2 diabetes. N Engl J Med. 2021;385(6):503–15. doi:10.1056/NEJMoa2107519
25. Aroda VR, Aberle J, Bardtrum L, Christiansen E, Knop FK, Gabery S, et al. Efficacy and safety of once-daily oral semaglutide 25 mg and 50 mg compared with 14 mg in adults with type 2 diabetes (PIONEER PLUS): a multicentre, randomised, phase 3b trial. Lancet. 2023;402(10403):693–704. doi:10.1016/S0140-6736(23)01127-3

The same references appear in the app's Disclaimer and references sheet, opened from the intro screen.

## Validation

The matching algorithm was independently checked against 100 randomly generated patient profiles, graded by logic written fresh from the source papers (not from the app's own code): 88% exact match, 91% evidence-consistent overall, after fixes to delivery-preference weighting, oral-delivery goal-matching, a BMI eligibility floor on weight-management recommendations, a goal-alignment tiebreaker prompted by a per-drug recall test (50 patients sampled per drug) that found Ozempic recall at only 64% (now 84%, with the other five drugs holding at 96–100%), and — most recently — Mounjaro's new FDA-approved cardiovascular-risk-reduction indication, re-validated across all three test suites at exact parity with the prior round. A round 7 re-validation (November 2026) used a rebuilt grader that scores against strict FDA labeling. It found diabetes-only drugs being recommended without a type 2 diagnosis, plus four smaller gaps. After the round 7b and 7c fixes (including separate MASLD and confirmed-MASH F2–F3 inputs), the app behaves correctly in 100% of the 100-case and 50-case suites (0 mismatches, every no-on-label case flagged). In the 350-case per-drug suite, six drugs are 100% evidence-consistent and Zepbound is 98%; its one miss is a documented grader limitation (see the round 7–7c sections of VALIDATION.md). A round 7d re-run after the November 20 interface update (references, About sheet, intro layout) reproduced these results exactly, with identical rankings in all 500 cases. Round 8 (December 2026) added an exhaustive sweep of every possible intake, which found a sleep-apnea reason chip shown below BMI 30. Round 9 fixed it, split the 25–29.9 BMI answer at the label's 27 cutoff, and tagged alternates in a different form than preferred. All 20,736 intakes now behave correctly, with no reason chip claiming an indication the patient doesn't have, and all seven drugs are 100% evidence-consistent in the per-drug suite. See [VALIDATION.md](VALIDATION.md) for the full method, the results of every round, and an honest breakdown of every remaining mismatch. The scripts that produced it are in `validation/`.

## Accessibility

Every text/background token pair is checked against WCAG AA in both themes (4.5:1 minimum; lowest pair is 4.75:1). Every tappable element meets the 44×44pt minimum, keyboard focus is visible throughout, sheets trap focus and close with Escape, and `prefers-reduced-motion` turns screen pushes into instant cuts. A Display sheet (the half-circle button in the navigation bar) switches Appearance between Automatic, Light and Dark, and Text size between Standard and Large; the choice is remembered on that device. All design tokens (color, type, shape, elevation, spacing, motion) are defined at the top of `index.html` and mirrored in `design-tokens.css`.

## Disclaimer

This tool is decision support only. It is not a medical device and has not been cleared or reviewed by the FDA. It summarizes published indications and trial evidence, and does not replace clinical judgment, a full review of the patient's chart, contraindication and drug-interaction screening, or shared decision-making with the patient. The prescribing clinician is solely responsible for all treatment decisions. Medication indications and trial findings summarized here can change as new evidence emerges — always confirm current FDA labeling and guidelines before applying them to patient care. The app repeats a version of this disclaimer on its own intro and results screens.

## License

See [LICENSE](LICENSE). Copyright © 2026 MDGadgetz LLC.

## Developer

Developed by MDGadgetz LLC. The same developer and license information appears in the app's About sheet, opened from the intro screen.
