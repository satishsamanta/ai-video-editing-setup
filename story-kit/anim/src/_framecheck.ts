import data from "./data.json";
import { camera, boxAt } from "./Story";
const shots = (data as any).shots, scenes = (data as any).scenes, rigs = (data as any).rigs;
// flags: a character cut by the view's left/right edge (partly in), or a head above the top edge
for (const s of shots) {
  const sc = scenes[s.scene]; if (!sc || sc.still) continue;
  const bad = new Set<string>();
  for (const q of [0.03, 0.25, 0.5, 0.75, 0.97]) {
    const f = Math.floor(s.f0 + (s.f1 - s.f0 - 1) * q);
    const v = camera(s, sc, f); const vw = 1920 / v.z;
    for (const c of sc.chars ?? []) {
      if (!rigs[c.who] || c.hide) continue;
      const w = s.act?.walk?.[c.who];
      if (w) { const [a, b] = w.frames ?? [0, s.f1 - s.f0]; const l = f - s.f0; if (l >= a && l <= b) continue; }
      const [a, b] = boxAt(s, sc, c, f);
      const vis = Math.min(b, v.vx + vw) - Math.max(a, v.vx);
      const frac = vis / (b - a);
      if (frac > 0.04 && frac < 0.96) bad.add(`${c.who} ${Math.round(frac * 100)}%@${q}`);
      const unit = (sc.unit ?? 560) * (c.s ?? 1);
      const top = c.y - unit * rigs[c.who].height;
      if (frac > 0.5 && top < v.vy + 4) bad.add(`${c.who} head above top@${q}`);
    }
  }
  if (bad.size) console.log(s.key, [...bad].join(", "));
}
