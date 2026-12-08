// Ranks every possible intake with the app's own CATALOG + scoreOption(),
// using renderResults()'s rule: score > 0, stable sort desc, top 3; else
// banner + top 2. Usage: node app_rank.js <index.html> <out.json>
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const app = new Function(src.slice(src.indexOf("var CATALOG = ["), src.indexOf("function iconFor")) + ";return {CATALOG, scoreOption};")();
const CO = ["cardiovascular", "bp", "cholesterol", "sleep-apnea", "fatty-liver", "mash", "ckd"];
const out = [];
for (const goal of ["weight-loss", "diabetes", "both"])
 for (const bmiRange of ["under25", "25-26", "27-29", "30-34", "35plus", "unsure"])
  for (const diabetesStatus of ["none", "prediabetes", "type2"])
   for (const delivery of ["injection", "oral", "either"])
    for (let m = 0; m < 128; m++) {
      const c = CO.filter((_, i) => (m >> i) & 1);
      const p = { goal, bmiRange, diabetesStatus, delivery, comorbidities: c.length ? c : ["none"] };
      const all = app.CATALOG.map(o => { const r = app.scoreOption(o, p); return { brand: o.brand, score: r.score, reasons: r.reasons }; });
      let shown = all.filter(r => r.score > 0).sort((a, b) => b.score - a.score).slice(0, 3);
      const fallback = !shown.length;
      if (fallback) shown = all.slice().sort((a, b) => b.score - a.score).slice(0, 2);
      out.push({ p, fallback, shown });
    }
fs.writeFileSync(process.argv[3], JSON.stringify(out));
