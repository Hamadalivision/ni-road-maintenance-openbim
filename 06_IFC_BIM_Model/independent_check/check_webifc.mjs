// Independent read-back of the two IFC 4.3 files with web-ifc (That Open Company; C++ parser and geometry
// engine compiled to WebAssembly, no IfcOpenShell code). Checks the schema, entity counts, the quantities of every
// work schedule, the geometry factors read by the budget rerun, the course quantities, and the volumes of the
// 3D course solids, and compares them with the IfcOpenShell round trip (../outputs/roundtrip_*.csv).
// Run: node check_webifc.mjs   (web-ifc installed with: npm install web-ifc)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as W from "web-ifc";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, "..", "outputs");
const api = new W.IfcAPI();
await api.Init();
const ver = JSON.parse(fs.readFileSync(path.join(HERE, "node_modules", "web-ifc", "package.json"), "utf8")).version;

const ids = (m, t) => { const v = api.GetLineIDsWithType(m, t); const a = []; for (let i = 0; i < v.size(); i++) a.push(v.get(i)); return a; };
const val = x => (x && typeof x === "object" && "value" in x) ? x.value : x;
const csv = f => { const [h, ...r] = fs.readFileSync(f, "utf8").trim().split(/\r?\n/); const k = h.split(","); return r.map(l => Object.fromEntries(l.split(",").map((v, i) => [k[i], v]))); };

// property sets and quantity sets of every object: objId -> {psetName: {prop: value}}
function psets(m) {
  const P = new Map();
  for (const rid of ids(m, W.IFCRELDEFINESBYPROPERTIES)) {
    const r = api.GetLine(m, rid, false);
    const d = api.GetLine(m, val(r.RelatingPropertyDefinition), false);
    const name = val(d.Name);
    const props = {};
    for (const ref of (d.HasProperties || d.Quantities || [])) {
      const p = api.GetLine(m, val(ref), false);
      const v = p.NominalValue ?? p.WeightValue ?? p.VolumeValue ?? p.LengthValue ?? p.AreaValue ?? p.CountValue;
      props[val(p.Name)] = val(v);
    }
    for (const o of r.RelatedObjects) {
      const id = val(o);
      if (!P.has(id)) P.set(id, {});
      P.get(id)[name] = props;
    }
  }
  return P;
}

const lines = [];
const log = s => { console.log(s); lines.push(s); };
log(`# Independent check of the IFC files with web-ifc ${ver}\n`);
log("web-ifc (That Open Company) parses STEP files and builds geometry with its own C++ code, compiled to WebAssembly; it shares no code with IfcOpenShell, which wrote the files and ran the first validation.\n");

// ------------------------------------------------------------------ network file
let t0 = Date.now();
const net = api.OpenModel(new Uint8Array(fs.readFileSync(path.join(OUT, "NI_road_network.ifc"))), { COORDINATE_TO_ORIGIN: false });
log(`## 1. NI_road_network.ifc\n\nSchema read by web-ifc: ${api.GetModelSchema(net)}; opened in ${((Date.now() - t0) / 1000).toFixed(0)} s.\n`);
const types = [["IfcRoad", W.IFCROAD], ["IfcRoadPart", W.IFCROADPART], ["IfcPavement", W.IFCPAVEMENT], ["IfcWorkSchedule", W.IFCWORKSCHEDULE], ["IfcTask", W.IFCTASK], ["IfcTaskTime", W.IFCTASKTIME], ["IfcRelAssignsToProduct", W.IFCRELASSIGNSTOPRODUCT]];
log("| Entity | Count |\n|---|---|");
for (const [n, t] of types) log(`| ${n} | ${ids(net, t).length.toLocaleString("en-GB")} |`);
const P = psets(net);

// tasks per schedule (IfcRelAssignsToControl from the work schedule)
const sched = new Map(ids(net, W.IFCWORKSCHEDULE).map(i => [i, val(api.GetLine(net, i, false).Name)]));
const taskOf = new Map();
for (const rid of ids(net, W.IFCRELASSIGNSTOCONTROL)) {
  const r = api.GetLine(net, rid, false);
  const c = val(r.RelatingControl);
  if (sched.has(c)) for (const o of r.RelatedObjects) taskOf.set(val(o), sched.get(c));
}
// tasks linked to a pavement
const onPav = new Set();
for (const rid of ids(net, W.IFCRELASSIGNSTOPRODUCT)) for (const o of api.GetLine(net, rid, false).RelatedObjects) onPav.add(val(o));

const ref = Object.fromEntries(csv(path.join(OUT, "roundtrip_network.csv")).map(r => [r.scenario, r]));
const S = {};
for (const tid of ids(net, W.IFCTASK)) {
  const sc = taskOf.get(tid) ?? "(none)";
  const q = P.get(tid) || {};
  const tq = q.NIRM_TreatmentQuantities || {}, cb = q.NIRM_CarbonA1A3 || {};
  const s = (S[sc] ??= { n: 0, pav: 0, t: 0, tg: 0, a: 0, c: 0, co2: 0 });
  s.n++; s.pav += onPav.has(tid); s.t += tq.Mass_Simple / 1000; s.tg += tq.Mass_Geometry / 1000; s.a += tq.Area_m2; s.c += tq.Cost_GBP; s.co2 += cb.Carbon_Geometry_kgCO2e / 1000;
}
log("\n### Work schedules: totals summed by web-ifc against the treatment plan (Step 04 / IfcOpenShell round trip)\n");
log("| Schedule | Tasks (web-ifc / plan) | On a pavement | Asphalt t, simple (web-ifc / plan) | Asphalt t, geometry (web-ifc / IfcOpenShell) | Cost £m (web-ifc / plan) | tCO2e geometry (web-ifc / Step 07) |\n|---|---|---|---|---|---|---|");
let maxd = { n: 0, t: 0, tg: 0, c: 0, co2: 0 };
for (const sc of Object.keys(S).sort()) {
  const s = S[sc], r = ref[sc];
  if (!r) { log(`| ${sc} | ${s.n} | | | | | |`); continue; }
  maxd.n = Math.max(maxd.n, Math.abs(s.n - +r.tasks_plan)); maxd.t = Math.max(maxd.t, Math.abs(s.t - +r.tonnes_plan));
  maxd.tg = Math.max(maxd.tg, Math.abs(s.tg - +r.tonnes_geometry_ifc)); maxd.c = Math.max(maxd.c, Math.abs(s.c / 1e6 - +r.cost_plan_gbp_m));
  maxd.co2 = Math.max(maxd.co2, Math.abs(s.co2 - +r.tco2e_geometry_step07));
  log(`| ${sc} | ${s.n} / ${r.tasks_plan} | ${s.pav} | ${s.t.toFixed(2)} / ${(+r.tonnes_plan).toFixed(2)} | ${s.tg.toFixed(2)} / ${(+r.tonnes_geometry_ifc).toFixed(2)} | ${(s.c / 1e6).toFixed(2)} / ${(+r.cost_plan_gbp_m).toFixed(2)} | ${s.co2.toFixed(1)} / ${(+r.tco2e_geometry_step07).toFixed(1)} |`);
}
log(`\nLargest difference: tasks ${maxd.n}, simple asphalt ${maxd.t.toFixed(3)} t, geometry asphalt ${maxd.tg.toFixed(3)} t, cost £${(maxd.c * 1e6).toFixed(0)} (the plan figure is rounded to £0.01m), carbon ${maxd.co2.toFixed(2)} tCO2e (the Step 07 figure is rounded to 0.1 t).`);

// geometry factors carried by the pavements (what the budget rerun reads back)
const F = {};
for (const pid of ids(net, W.IFCPAVEMENT)) {
  const g = (P.get(pid) || {}).NIRM_GeometryFactor;
  if (!g) continue;
  const k = `${Number(g.OverlayTonnesFactor).toFixed(4)} / ${Number(g.OverlayTonnesFactor_RecordedPractice).toFixed(4)}`;
  F[k] = (F[k] || 0) + 1;
}
log("\n### Geometry factors on the pavements (NIRM_GeometryFactor: OverlayTonnesFactor, no planing / OverlayTonnesFactor_RecordedPractice)\n\n| Factors | Pavements |\n|---|---|");
for (const [k, n] of Object.entries(F).sort()) log(`| ${k} | ${n.toLocaleString("en-GB")} |`);
api.CloseModel(net);

// ------------------------------------------------------------------ sample file
t0 = Date.now();
const smp = api.OpenModel(new Uint8Array(fs.readFileSync(path.join(OUT, "NI_sample_roads.ifc"))), { COORDINATE_TO_ORIGIN: false });
log(`\n## 2. NI_sample_roads.ifc\n\nSchema read by web-ifc: ${api.GetModelSchema(smp)}; opened in ${((Date.now() - t0) / 1000).toFixed(1)} s.\n`);
log("| Entity | Count |\n|---|---|");
for (const [n, t] of [["IfcAlignment", W.IFCALIGNMENT], ["IfcRoadPart", W.IFCROADPART], ["IfcPavement", W.IFCPAVEMENT], ["IfcCourse", W.IFCCOURSE], ["IfcTriangulatedFaceSet", W.IFCTRIANGULATEDFACESET]]) log(`| ${n} | ${ids(smp, t).length} |`);
const Ps = psets(smp);
let wt = 0, co2 = 0;
const name = {};
for (const cid of ids(smp, W.IFCCOURSE)) {
  const q = Ps.get(cid) || {};
  wt += (q.Qto_CourseBaseQuantities?.Weight ?? 0) / 1000; co2 += (q.NIRM_CarbonA1A3?.Carbon_kgCO2e ?? 0) / 1000;
  name[cid] = val(api.GetLine(smp, cid, false).Name);
}
log(`\nCourse weight summed from Qto_CourseBaseQuantities by web-ifc: ${wt.toLocaleString("en-GB", { maximumFractionDigits: 1 })} t (IfcOpenShell and Step 05: 143,068.4 t); course carbon ${co2.toLocaleString("en-GB", { maximumFractionDigits: 1 })} tCO2e.`);

// volumes of the course solids from the web-ifc geometry engine (signed tetrahedra of the closed meshes)
const vol = {};
api.StreamAllMeshesWithTypes(smp, [W.IFCCOURSE], mesh => {
  let v = 0;
  for (let i = 0; i < mesh.geometries.size(); i++) {
    const pg = mesh.geometries.get(i);
    const g = api.GetGeometry(smp, pg.geometryExpressID);
    const V = api.GetVertexArray(g.GetVertexData(), g.GetVertexDataSize());
    const I = api.GetIndexArray(g.GetIndexData(), g.GetIndexDataSize());
    const M = pg.flatTransformation;
    const p = k => { const x = V[6 * k], y = V[6 * k + 1], z = V[6 * k + 2]; return [M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], M[2] * x + M[6] * y + M[10] * z + M[14]]; };
    for (let j = 0; j < I.length; j += 3) {
      const a = p(I[j]), b = p(I[j + 1]), c = p(I[j + 2]);
      v += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6;
    }
    g.delete();
  }
  vol[name[mesh.expressID]] = Math.abs(v);
});
const rg = csv(path.join(OUT, "roundtrip_geometry.csv"));
log("\n### 3D course solids: volume from the web-ifc geometry engine against the IfcOpenShell geometry kernel\n\n| Course | web-ifc m³ | IfcOpenShell m³ | Ratio |\n|---|---|---|---|");
let maxr = 0;
for (const r of rg) {
  const [sid, ...rest] = r.course.split(" ");
  const key = Object.keys(vol).find(k => k.startsWith(sid + " ") && k.toLowerCase().includes(rest[0]));
  const w = vol[key];
  maxr = Math.max(maxr, Math.abs(w / +r.mesh_volume_m3 - 1));
  log(`| ${r.course} | ${w?.toFixed(2)} | ${(+r.mesh_volume_m3).toFixed(2)} | ${(w / +r.mesh_volume_m3).toFixed(4)} |`);
}
log(`\nLargest volume difference between the two geometry engines: ${(100 * maxr).toFixed(2)}%. Course solids found: ${Object.keys(vol).length}.`);
api.CloseModel(smp);
fs.writeFileSync(path.join(OUT, "independent_check_webifc.md"), lines.join("\n") + "\n");
console.log("\nwritten outputs/independent_check_webifc.md");
