// Pose logic for cutout puppets. Everything is a pure function of the frame number.
import data from "./data.json";
import type { Rig, RigPart } from "./Puppet";

export const FPS = 25;
export type Pose = {
  rig: string;                       // which rig to draw: front rig (who) or side rig (side_who)
  angles: Record<string, number>;    // css degrees per part, relative to the parent
  shift: Record<string, number[]>;   // extra translate per part (rig px), before its rotation
  bob: number; rootX: number; rootY: number;
  mouth: number; blink: boolean;
  dx: number;                        // scene px travel (walks)
  sprite: string | null; mix: number; head: string | null; squash: number;
  walkDir?: number;                  // +1 / -1 while walking: the walker always faces where it goes
};

export const hash = (s: string, n = 0) => {
  let h = 2166136261 ^ n;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return ((h >>> 0) % 10000) / 10000;
};
const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const smooth = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const RIGS = data.rigs as unknown as Record<string, Rig>;

// ------------------------------------------------------------------ front-rig gestures (small motion only)
// [shoulder, elbow, wrist] in css degrees for a rig facing RIGHT. F = near arm (viewer-left), B = far arm.
// Shoulders are clamped to +-45; bigger poses are drawn sprites (rig.poses).
type Arm3 = [number, number, number];
const GESTURES: Record<string, { F?: Arm3; B?: Arm3; wobble?: number; shake?: number; laugh?: boolean }> = {
  // Talking gestures stay small and never fold a forearm
  // across the body; the far arm only comes a little forward, the near arm only opens outward
  explain: { B: [-14, -30, -10], wobble: 6 },
  explain2: { F: [10, 14, 10], wobble: 5 },
  exclaim: { F: [14, 16, 12], B: [-16, -24, -12], wobble: 4 },
  hold: { B: [-10, -50, 0] },
  talk: {},                                   // head nods only, arms at rest
  worried: {},                                // arms at rest
  rest: {},
  // fallbacks when a character has no drawn sprite for these
  point: { B: [-38, -12, 0] },
  fist: { B: [-30, -112, 0], shake: 7 },
  plead: { F: [-18, -72, -18], B: [-14, -70, 18] },
  namaste: { F: [-30, -100, 0], B: [-14, -96, 0] },
  offer: { B: [-40, -38, 0] },
  stop: { B: [-45, -82, -10] },
  belly: { F: [-14, -62, 0], B: [-10, -56, 0], laugh: true },
  cheer: { F: [45, 62, 0], B: [-45, -62, 0], wobble: 8 },
  pour: { B: [-45, -40, 0], F: [-30, -60, 0] },
  yum: { F: [-20, -82, 0] },
  shock: { F: [-30, -110, 0], B: [-20, -100, 0] },
  yuck: { B: [-45, -62, 0] },
};
// Per character: the most degrees an arm may open, for drawings whose cut edge shows when it opens wider, e.g. { boy: 12 }
const ARM_LIMIT: Record<string, number> = {};
const FORE_LIMIT: Record<string, number> = {};
const LAUGH = new Set(["belly", "cheer", "yum", "laugh", "itch", "itch2"]);
// max forearm fold back down per degree of raised-out upper arm (see the end of pose())
const ELBOW_FOLD: Record<string, number> = {};
// per-rig gesture angle caps (multiplier on the F/B arm angles) so hands never cross the face
// or cut through the costume. Only the listed rig+gesture pairs change; everything else is unchanged.
const GESTURE_SCALE: Record<string, Record<string, number>> = {
  // man: { explain2: 0.35, point: 0.35 },
};
const scaleGesture = (rig: string, name: string) => {
  const G = GESTURES[name] ?? GESTURES.explain;
  const k = GESTURE_SCALE[rig]?.[name];
  if (k === undefined) return G;
  return { ...G, F: G.F?.map((v) => v * k), B: G.B?.map((v) => v * k) };
};
// work poses with a drawn tool (hoe, ladle): a slow chop/stir loop while the character is NOT talking
const WORK: Record<string, { hz: number; bob: number; tilt: number }> = {
  dig: { hz: 0.75, bob: 9, tilt: 2.2 },
  stir: { hz: 0.55, bob: 2, tilt: 2.4 },
};

type Voice = { who: string; key: string; f0: number; lv: number[] };
const VOICES = data.voices as Voice[];

export const voiceLevel = (who: string, f: number) => {
  for (const v of VOICES) {
    if (v.who === who && f >= v.f0 && f < v.f0 + v.lv.length) return { lv: v.lv[f - v.f0], v };
  }
  return null;
};

const mouthShape = (lv: number, f: number, who: string) => {
  if (lv < 0.14) return 0;
  if (lv < 0.38) return 1;
  if (lv < 0.66) return hash(who, Math.floor(f / 3)) > 0.65 ? 4 : 2;
  return 3;
};

export type Shot = {
  key: string; scene: string; f0: number; f1: number; who: string; text: string; idx: number;
  act?: Record<string, any>;
};
const SHOTS = data.shots as unknown as Shot[];

export const gestureFor = (shot: Shot, who: string): string | null => {
  const poses: Record<string, string> = shot.act?.poses ?? {};
  if (poses[who]) return poses[who];
  if (shot.who !== who) return null;
  const a = shot.act?.gesture;
  if (a) return a as string;
  const t = shot.text.trim();
  const r = hash(shot.key);
  if (t.endsWith("!")) return r > 0.5 ? "point" : "exclaim";
  if (t.endsWith("?")) return "explain";
  return r > 0.5 ? "explain" : "explain2";
};

const neighbour = (shot: Shot, d: number) => {
  const i = SHOTS.findIndex((s) => s.key === shot.key);
  const n = SHOTS[i + d];
  return n && n.scene === shot.scene ? n : null;
};

// ------------------------------------------------------------------ geometry helpers
type P = [number, number];
const rotP = (p: P, c: number[], a: number): P => {
  const r = (a * Math.PI) / 180, cs = Math.cos(r), sn = Math.sin(r);
  const dx = p[0] - c[0], dy = p[1] - c[1];
  return [c[0] + dx * cs - dy * sn, c[1] + dx * sn + dy * cs];
};
const partsOf = (rig: Rig) => {
  const m: Record<string, RigPart> = {};
  rig.parts.forEach((p) => (m[p.name] = p));
  return m;
};
// drawn angle of a segment from a to b, measured from straight down, forward (+x) positive
const drawnFwd = (a: number[], b: number[]) => (Math.atan2(b[0] - a[0], b[1] - a[1]) * 180) / Math.PI;

// ------------------------------------------------------------------ gait
type Keys = [number, number][];
type Gait = { hip: Keys; knee: Keys; foot: Keys; arm: number; elbow: [number, number]; lean: number; stance: number; run: boolean };
// hip: thigh forward angle; knee: flexion; foot: world pitch (toe up +). Phase 0 = this leg's heel strike.
const WALK: Gait = {
  hip: [[0, 22], [0.12, 19], [0.3, 7], [0.5, -9], [0.62, -15], [0.75, -1], [0.88, 18], [1, 22]],
  knee: [[0, 3], [0.12, 17], [0.3, 6], [0.5, 7], [0.62, 36], [0.74, 60], [0.88, 22], [1, 3]],
  foot: [[0, 15], [0.1, 0], [0.46, 0], [0.56, -12], [0.65, -30], [0.76, -6], [0.9, 7], [1, 15]],
  arm: 20, elbow: [8, 30], lean: 3, stance: 0.62, run: false,
};
const RUN: Gait = {
  hip: [[0, 30], [0.15, 16], [0.35, -24], [0.48, -14], [0.65, 18], [0.82, 44], [1, 30]],
  knee: [[0, 16], [0.12, 36], [0.3, 16], [0.42, 48], [0.56, 104], [0.72, 96], [0.88, 40], [1, 16]],
  foot: [[0, 8], [0.12, 0], [0.28, -24], [0.4, -42], [0.6, -6], [0.85, 10], [1, 8]],
  arm: 40, elbow: [80, 95], lean: 9, stance: 0.38, run: true,
};
// periodic Catmull-Rom through the keys
const curve = (k: Keys, ph: number) => {
  const t = ((ph % 1) + 1) % 1;
  let i = 0;
  while (i < k.length - 2 && k[i + 1][0] <= t) i++;
  const [t1, v1] = k[i], [t2, v2] = k[i + 1];
  const v0 = i > 0 ? k[i - 1][1] : k[k.length - 2][1];
  const v3 = i + 2 < k.length ? k[i + 2][1] : k[1][1];
  const u = (t - t1) / Math.max(1e-6, t2 - t1);
  return 0.5 * (2 * v1 + (-v0 + v2) * u + (2 * v0 - 5 * v1 + 4 * v2 - v3) * u * u + (-v0 + 3 * v1 - 3 * v2 + v3) * u * u * u);
};

type LegPose = { hip: number; knee: number; foot: number; lift: number };
const legAt = (g: Gait, ph: number, amp: number, stiff: boolean): LegPose => {
  const hip = curve(g.hip, ph) * amp;
  const knee = stiff ? 0 : curve(g.knee, ph) * (0.55 + 0.45 * amp);
  const foot = curve(g.foot, ph) * (0.6 + 0.4 * amp);
  const t = ((ph % 1) + 1) % 1;
  // stiff (dhoti) legs: lift the swinging leg up under the clothes instead of bending a knee
  const lift = stiff && t > g.stance ? Math.sin(((t - g.stance) / (1 - g.stance)) * Math.PI) * 46 * amp : 0;
  return { hip, knee, foot, lift };
};

type Geo = { hip: number[]; knee?: number[]; ankle: number[]; heel: P; toe: P; thighD: number; shinD: number; farOff: number[];
  shoulder: number[]; elbow: number[]; wrist: number[]; armD: number; foreD: number; torso: number[]; stiff: boolean };
const GEO: Record<string, Geo> = {};
const geo = (rig: Rig): Geo => {
  if (GEO[rig.name]) return GEO[rig.name];
  const P = partsOf(rig);
  const hip = P.thighN.pivot, ankle = P.footN.pivot, knee = P.shinN?.pivot;
  const stiff = !P.shinN;
  const g: Geo = {
    hip, knee, ankle, heel: rig.walk!.heel as P, toe: rig.walk!.toe as P, stiff,
    thighD: drawnFwd(hip, knee ?? ankle), shinD: knee ? drawnFwd(knee, ankle) : 0,
    farOff: P.thighF?.offset ?? [0, 0],
    shoulder: P.armN.pivot, elbow: P.foreN.pivot, wrist: P.handN.pivot,
    armD: drawnFwd(P.armN.pivot, P.foreN.pivot), foreD: drawnFwd(P.foreN.pivot, P.handN.pivot), torso: P.torso.pivot,
  };
  GEO[rig.name] = g;
  return g;
};

// css angles for one leg, relative to parents (torso css = lean)
const legAngles = (G: Geo, L: LegPose, lean: number) => {
  const thighW = -(L.hip - G.thighD);
  const shinW = G.stiff ? thighW : -((L.hip - L.knee) - G.shinD);
  const footW = -L.foot;
  return { thigh: thighW - lean, shin: shinW - thighW, foot: footW - shinW, thighW, shinW, footW };
};
// world points of heel and toe for a leg (before root translate), legs hang from the torso pivot = hip
const legPoints = (G: Geo, L: LegPose, lean: number, off: number[]) => {
  const a = legAngles(G, L, lean);
  const tf = (p: P): P => {
    let q = rotP(p, G.ankle, a.foot);
    if (!G.stiff) q = rotP(q, G.knee!, a.shin);
    q = [q[0], q[1] - L.lift];
    q = rotP(q, G.hip, a.thigh);
    q = [q[0] + off[0], q[1] + off[1]];
    return rotP(q, G.torso, lean);
  };
  return { heel: tf(G.heel), toe: tf(G.toe) };
};

type Track = { x: number[]; y: number[]; ph: number[]; amp: number; g: Gait };
const TRACKS = new Map<string, Track>();
const simulate = (G: Geo, g: Gait, amp: number, freq: number, n: number, floor: number) => {
  const xs: number[] = [], ys: number[] = [], phs: number[] = [];
  let x = 0, prev: { leg: number; pt: "heel" | "toe"; p: P } | null = null, v = 0;
  for (let k = 0; k <= n; k++) {
    const ph = (k / FPS) * freq;
    const legs = [0, 0.5].map((o) => legAt(g, ph + o, amp, G.stiff));
    const pts = legs.map((L, i) => legPoints(G, L, g.lean, i ? G.farOff : [0, 0]));
    const low = Math.max(...pts.flatMap((q) => [q.heel[1], q.toe[1]]));
    // stance leg: the one whose phase is earliest in its stance window
    const phs2 = [0, 0.5].map((o) => (((ph + o) % 1) + 1) % 1);
    const st = [0, 1].filter((i) => phs2[i] < g.stance).sort((a, b) => phs2[a] - phs2[b]);
    let y = floor - low;
    if (st.length) {
      const i = st[0];
      const pt: "heel" | "toe" = phs2[i] < 0.3 ? "heel" : "toe";
      const p = pts[i][pt];
      if (prev && prev.leg === i && prev.pt === pt) {
        const d = -(p[0] - prev.p[0]);
        x += d; v = d;
      } else if (prev) {
        x += v;
      }
      prev = { leg: i, pt, p };
    } else {
      x += v; prev = null;
      // flight: rise in an arc between steps
      const t = phs2.map((q) => (q - g.stance) / (0.5 - g.stance)).find((q) => q >= 0 && q <= 1) ?? 0;
      y -= Math.sin(t * Math.PI) * 22 * amp;
    }
    xs.push(x); ys.push(y); phs.push(ph);
  }
  return { xs, ys, phs };
};

const walkTrack = (who: string, rig: Rig, shot: Shot, w: any, unit: number): Track => {
  const key = `${who}|${shot.key}|${unit}`;
  const hit = TRACKS.get(key);
  if (hit) return hit;
  const G = geo(rig);
  const g = w.run ? RUN : WALK;
  const [a, b] = w.frames ?? [0, shot.f1 - shot.f0];
  const n = Math.max(1, b - a);
  const s = (unit * rig.height) / (rig.foot[1] - rig.top);
  const dist = Math.abs(w.to - w.from) / s;
  const floor = rig.foot[1];
  const T = n / FPS;
  const f0 = w.run ? 1.25 : 0.95;
  const D1 = (() => { const r = simulate(G, g, 1, 1, FPS * 2, floor); return r.xs[FPS * 2] / 2; })();
  let amp = dist / (D1 * f0 * T), freq = f0;
  const aMax = w.run ? 1.25 : 1.3, aMin = 0.55;
  if (amp > aMax) { amp = aMax; freq = dist / (D1 * amp * T); }
  if (amp < aMin) { amp = aMin; freq = dist / (D1 * amp * T); }
  freq = clamp(freq, 0.45, 2.2);
  const r = simulate(G, g, amp, freq, n, floor);
  const k = dist / Math.max(1, r.xs[n]);
  const tr: Track = { x: r.xs.map((v) => v * k * s), y: r.ys, ph: r.phs, amp, g };
  TRACKS.set(key, tr);
  return tr;
};

// ------------------------------------------------------------------ main
export function pose(who: string, f: number, shot: Shot, unit = 560): Pose {
  const t = f / FPS;
  const ph = hash(who) * 6.28;
  const vl = voiceLevel(who, f);
  // idle life: a listener only breathes (slow, small); the speaker moves a little more.
  // Each arm moves as one piece (same phase for arm, forearm and hand), so hands never drift on their own.
  const live = vl ? 1 : 0.35;
  const p: Pose = {
    rig: who, angles: {}, shift: {}, bob: Math.sin(t * 2 * Math.PI / 3.6 + ph) * 2.5 * live, rootX: 0, rootY: 0,
    mouth: 0, blink: false, dx: 0, sprite: null, mix: 0, head: null, squash: 1,
  };
  const A = p.angles;
  A.torso = Math.sin(t * 2 * Math.PI / 5.3 + ph) * 0.6 * live;
  A.head = Math.sin(t * 2 * Math.PI / 4.6 + ph) * 1.4 * (vl ? 1 : 0.5);
  const aF = Math.sin(t * 2 * Math.PI / 4.8 + ph), aB = Math.sin(t * 2 * Math.PI / 5.1 + ph + 1);
  A.armF = aF * 1.4 * live; A.foreF = aF * 1.2 * live; A.handF = aF * live;
  A.armB = aB * -1.4 * live; A.foreB = aB * -1.2 * live; A.handB = aB * -live;

  const period = Math.round((2.4 + hash(who, 7) * 2.2) * FPS);
  const bf = (f + Math.round(hash(who, 3) * period)) % period;
  p.blink = bf < 3;

  if (vl) {
    p.mouth = mouthShape(vl.lv, f, who);
    A.head += Math.sin(t * 9 + ph) * 2.2 * clamp(vl.lv);
    p.bob += -clamp(vl.lv) * 3;
  }
  const heads = shot.act?.expr ?? {};
  if (heads[who]) p.head = heads[who];
  if (shot.act?.heads?.[who] !== undefined) A.head += shot.act.heads[who];
  if (shot.act?.leans?.[who] !== undefined) A.torso += shot.act.leans[who];

  const local = f - shot.f0;
  const len = shot.f1 - shot.f0;
  // rubbing / fidgeting in place (scene px, e.g. rubbing pods on a trunk)
  const jig = shot.act?.jiggle?.[who];
  if (jig) p.dx += Math.sin(t * 2 * Math.PI * 2.2) * jig;
  const walk = shot.act?.walk?.[who];
  let gestureStart = 0;
  if (walk) {
    const [a, b] = walk.frames ?? [0, len];
    gestureStart = b + 2;
    const side = RIGS[`side_${who}`];
    if (local >= a && local <= b && side) {
      const tr = walkTrack(who, side, shot, walk, unit);
      const k = local - a;
      const G = geo(side);
      const g = tr.g;
      p.rig = side.name;
      p.walkDir = Math.sign(walk.to - walk.from) || undefined;
      p.dx = Math.sign(walk.to - walk.from) * tr.x[k];
      p.rootY = tr.y[k];
      p.bob = 0;
      const lean = g.lean + (vl ? -1 : 0);
      const SA: Record<string, number> = { torso: lean };
      const legs = [0, 0.5].map((o) => legAt(g, tr.ph[k] + o, tr.amp, G.stiff));
      ["N", "F"].forEach((s, i) => {
        const la = legAngles(G, legs[i], lean);
        SA["thigh" + s] = la.thigh; SA["shin" + s] = la.shin; SA["foot" + s] = la.foot;
        if (legs[i].lift) p.shift["thigh" + s] = [0, -legs[i].lift];
      });
      // arms swing opposite to the leg on the same side
      ["N", "Far"].forEach((s, i) => {
        const lph = tr.ph[k] + (i ? 0.5 : 0);
        const sw = -Math.cos(2 * Math.PI * (lph - 0.04)) * g.arm * tr.amp;
        const el = g.run ? lerp(g.elbow[0], g.elbow[1], 0.5 + 0.5 * Math.sin(2 * Math.PI * lph))
          : lerp(g.elbow[0], g.elbow[1], clamp(sw / (g.arm * tr.amp)));
        const armW = -(sw - G.armD);
        const foreW = -((sw + el) - G.foreD);
        SA["arm" + s] = armW - lean;
        SA["fore" + s] = foreW - armW;
        SA["hand" + s] = -Math.sin(2 * Math.PI * (lph - 0.15)) * 6;
      });
      SA.head = -lean * 0.6 + Math.sin(2 * Math.PI * tr.ph[k] * 2) * 1.5 + (vl ? Math.sin(t * 9 + ph) * 2 * clamp(vl.lv) : 0);
      SA.scarf = Math.sin(2 * Math.PI * tr.ph[k] * 2 + 0.6) * 1.2;
      p.angles = SA;
      if (k < 2) p.squash = [0.84, 0.93][k];
      return p;
    }
    if (local > b) {
      p.dx = walk.to - walk.from;
      if (local - b <= 2 && side) p.squash = [0.86, 0.93, 0.98][local - b];
    } else if (local < a) {
      p.dx = 0;
    }
  }

  // standing in profile (side rig, legs as drawn), e.g. peeking out from behind a pillar or a trunk;
  // a forward lean tips the body from the hip while the legs stay planted
  const sideRig = RIGS[`side_${who}`];
  if (shot.act?.side?.[who] && sideRig) {
    const lean = (shot.act?.leans?.[who] ?? 0) + Math.sin(t * 2 * Math.PI / 5.3 + ph) * 0.5 * live;
    p.rig = sideRig.name;
    p.angles = { torso: lean, head: A.head - lean * 0.3, thighN: -lean, thighF: -lean };
    p.shift = {};
    return p;
  }

  // gesture: sprite or small rotation
  const g = gestureFor(shot, who);
  if (g && g !== "rest") {
    const rig = RIGS[who];
    const prevSame = !walk && neighbour(shot, -1) && gestureFor(neighbour(shot, -1)!, who) === g;
    const nextSame = neighbour(shot, 1) && gestureFor(neighbour(shot, 1)!, who) === g;
    const held = !!shot.act?.poses?.[who];
    const s0 = gestureStart + (held ? 1 : 3);
    // a held pose that opens or closes a scene is simply there: no crossfade across a cut
    const vin = prevSame || (held && !walk && !neighbour(shot, -1)) ? 1 : clamp((local - s0) / 3);
    const vout = nextSame || (held && !neighbour(shot, 1)) ? 1 : 1 - clamp((local - (len - (held ? 4 : 7))) / 3);
    const env = Math.min(vin, vout);
    if (rig?.poses?.[g]) {
      p.sprite = g;
      p.mix = env;
      // laughing bounce only while this character is actually talking/laughing
      if (LAUGH.has(g) && vl) p.bob += Math.abs(Math.sin(t * 2 * Math.PI * 2.6)) * -6 * env * clamp(vl.lv + 0.3);
      A.torso += Math.sin(t * 2 * Math.PI * (vl ? 0.5 : 0.22) + ph) * (vl ? 1 : 0.35) * env;
      const wk = WORK[g];
      if (wk && !vl) {
        const c = t * wk.hz + hash(who, 5);
        p.bob += -Math.pow(Math.abs(Math.sin(c * Math.PI)), 3) * wk.bob * env;
        A.torso += Math.sin(c * 2 * Math.PI) * wk.tilt * env;
      }
    } else {
      const G = scaleGesture(p.rig, g);
      const e = smooth(env);
      // a held gesture on a listener stays still; only the speaker's hands talk
      const wob = G.wobble && vl ? Math.sin(t * 2 * Math.PI * 1.3 + ph) * G.wobble * 0.7 * clamp(vl.lv + 0.2) : 0;
      const sh = G.shake && vl ? Math.sin(t * 2 * Math.PI * 4.5) * G.shake : 0;
      if (G.F) {
        A.armF = lerp(A.armF, G.F[0] + wob * 0.3, e); A.foreF = lerp(A.foreF, G.F[1] + wob + sh, e);
        A.handF = lerp(A.handF, G.F[2] + wob * 0.8, e);
      }
      if (G.B) {
        A.armB = lerp(A.armB, G.B[0] - wob * 0.3, e); A.foreB = lerp(A.foreB, G.B[1] - wob - sh, e);
        A.handB = lerp(A.handB, G.B[2] - wob * 0.8, e);
      }
      if (G.laugh && vl) p.bob += Math.abs(Math.sin(t * 2 * Math.PI * 2.6)) * -5 * e;
    }
  }
  A.armF = clamp(A.armF, -45, 45);
  A.armB = clamp(A.armB, -45, 45);
  // rigs whose upper-arm sprite has a straight cut edge at the shoulder/armpit that shows when
  // the arm opens out: keep the upper arm near the body
  const lim = ARM_LIMIT[p.rig];
  if (lim !== undefined) { A.armF = clamp(A.armF, -lim, lim); A.armB = clamp(A.armB, -lim, lim); }
  const flim = FORE_LIMIT[p.rig];
  if (flim !== undefined) { A.foreF = clamp(A.foreF, -flim, flim); A.foreB = clamp(A.foreB, -flim, flim); }
  // rigs whose elbow breaks when a raised-out upper arm folds the forearm back down:
  // limit that fold to a fraction of the arm angle
  const ef = ELBOW_FOLD[p.rig];
  if (ef !== undefined) {
    if (A.armF > 0) A.foreF = Math.max(A.foreF, -A.armF * ef);
    if (A.armB < 0) A.foreB = Math.min(A.foreB, -A.armB * ef);
  }
  return p;
}

// heel-strike frames (absolute) of every walk, for footstep sounds
export const allSteps = () => {
  const out: { f: number; who: string; run: boolean }[] = [];
  const scenes = data.scenes as unknown as Record<string, { unit?: number }>;
  for (const line of SHOTS) {
    // walks can sit on the line or on one of its camera cuts (then only the steps inside that cut are heard)
    const cuts = ((line as any).cuts ?? [{ f0: line.f0, f1: line.f1, act: {} }]) as { f0: number; f1: number; act?: Record<string, any> }[];
    for (const c of cuts) {
      const act = { ...(line.act ?? {}), ...(c.act ?? {}) };
      const shot = { ...line, act };
      const walks = act.walk ?? {};
      for (const who of Object.keys(walks)) {
        const side = RIGS[`side_${who}`];
        if (!side) continue;
        const w = walks[who];
        const tr = walkTrack(who, side, shot, w, scenes[act.sc ?? line.scene]?.unit ?? 560);
        const [a] = w.frames ?? [0];
        for (let k = 1; k < tr.ph.length; k++) {
          const f = line.f0 + a + k;
          if (f >= c.f0 && f < c.f1 && Math.floor(tr.ph[k] * 2) !== Math.floor(tr.ph[k - 1] * 2)) out.push({ f, who, run: !!w.run });
        }
      }
    }
  }
  return out;
};
