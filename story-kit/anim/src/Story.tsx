import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import data from "./data.json";
import { Puppet, Rig, Hold } from "./Puppet";
import { pose, Shot, FPS } from "./anim";
import { Outro } from "./Outro"; // moral card + end card after the last line

const W = 1920, H = 1080;
type Ch = { who: string; x: number; y: number; facing: "l" | "r"; z?: number; s?: number; hide?: boolean; float?: number }; // float: ghost hover (px) // s: size (background extras); hide: hiding behind a fg layer, left out of the framing
type Prop = { name: string; x: number; y: number; w: number; z?: number; flip?: boolean; rot?: number; fadeIn?: number };
// a prop thrown through the air during a shot (frames relative to the shot start); stays where it lands
type Fly = { name: string; from: [number, number]; to: [number, number]; frames: [number, number]; w: number; arc?: number; spin?: number; z?: number };
type Scene = {
  still?: boolean; plate?: string; yOff?: number; unit?: number; night?: boolean; tint?: string;
  chars?: Ch[]; props?: Prop[]; holds?: Record<string, Hold[]>; wide?: [number, number];
  fg?: { src: string; z: number }[]; // plate-sized foreground layers (e.g. a tree trunk someone hides behind)
};
const RIGS = data.rigs as unknown as Record<string, Rig>;
const PROPS = data.props as Record<string, { src: string; w: number; h: number }>;
const SCENES = data.scenes as unknown as Record<string, Scene>;
type Cut = { f0: number; f1: number; key: string; idx: number; punch?: boolean; act?: Record<string, any> };
const SHOTS = data.shots as unknown as (Shot & { focus: string; punch?: boolean; fadeIn?: [number, string]; fadeOut?: [number, string]; cuts?: Cut[] })[];
// A full-frame still inside a shot: est_* / insert_* (3:2 images) or cu_* (close-up head over the blurred plate)
type Still = { img: string; cu?: boolean; z0?: number; z1?: number; cx?: number; cy?: number; x?: number; flip?: boolean;
  bg?: string; tint?: string; flicker?: boolean; title?: boolean };

const TINTS: Record<string, string | undefined> = {
  night: "brightness(0.62) saturate(0.75) hue-rotate(-8deg)",
  evening: "brightness(0.93) saturate(1.06) sepia(0.14)",
  warm: "brightness(0.88) saturate(1.12) sepia(0.28)",
  amavas: "brightness(0.4) saturate(0.55) hue-rotate(-10deg)", // moonless night, faces hard to make out
  lit: "brightness(0.97) saturate(1.12) sepia(0.22)", // many lanterns
  "": undefined,
};
const ease = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * (3 - 2 * t); };

// body width of a rig at rest (rig px): centre offset from the foot and half width
const BODY: Record<string, [number, number]> = {};
const bodyOf = (who: string): [number, number] => {
  if (BODY[who]) return BODY[who];
  const rig = RIGS[who];
  let a = Infinity, b = -Infinity;
  // parts without a width must not turn the body box into NaN (that killed every camera zoom)
  rig.parts.forEach((p) => { if (!(p.w > 0)) return; a = Math.min(a, p.x); b = Math.max(b, p.x + p.w); });
  BODY[who] = [(a + b) / 2 - rig.foot[0], (b - a) / 2];
  return BODY[who];
};

// one character's unit (scene unit times its own size)
const uOf = (sc: Scene, c: Ch) => (sc.unit ?? 560) * (c.s ?? 1);

// horizontal extent of a character's body (scene px) at frame f
export const boxAt = (shot: typeof SHOTS[0], sc: Scene, c: Ch, f: number): [number, number] => {
  const unit = uOf(sc, c);
  const rig = RIGS[c.who];
  const s = (unit * rig.height) / (rig.foot[1] - rig.top);
  const ps = pose(c.who, f, (shot as any).pl ?? shot, unit);
  const x = (shot.act?.x?.[c.who] ?? c.x) + ps.dx;
  const facing = shot.act?.facing?.[c.who] ?? c.facing;
  const [off, half] = bodyOf(c.who);
  const mid = x + off * s * (facing === "l" ? -1 : 1);
  return [mid - half * s * 1.1, mid + half * s * 1.1];
};

// Keep every character either clearly in the frame or out of it: no half faces at the edges.
// Widen the shot to take in anyone the speaker shot would cut; if the group is too wide for the
// plate, slide the frame so that person leaves it.
const frameAround = (shot: typeof SHOTS[0], sc: Scene, spWho: string, cx: number, z0: number, z1: number) => {
  const fm = Math.floor((shot.f0 + shot.f1) / 2);
  const box = (c: Ch) => boxAt(shot, sc, c, fm);
  const chars = sc.chars ?? [];
  const sp = chars.find((c) => c.who === spWho);
  if (!sp) return { cx, z0, z1 };
  const z0max = Math.max(z0, z1), ratio = Math.min(z0, z1) / z0max;
  const others = chars.filter((c) => c !== sp && RIGS[c.who] && !c.hide).map((c) => box(c))
    .sort((p, q) => Math.abs((p[0] + p[1]) / 2 - cx) - Math.abs((q[0] + q[1]) / 2 - cx));
  // the frame breathes between zmin and zmax: anyone touched by the widest view is either taken in
  // completely (zooming out if needed, never below zoom 1) or, if the group is wider than the plate, slid out
  let zmax = z0max, L = 0, R = 0, ccx = cx;
  let outs: [number, number][] = [];
  for (let it = 0; it < 5; it++) {
    [L, R] = box(sp);
    outs = [];
    const vwW = Math.min(W, W / (zmax * ratio) + 40);
    // the real view stops at the plate edges
    const vl = Math.max(0, Math.min(W - vwW, ccx - vwW / 2)), vr = vl + vwW;
    for (const [a, b] of others) {
      if (b < vl || a > vr) continue;
      const nl = Math.min(L, a), nr = Math.max(R, b);
      if (nr - nl <= W * ratio - 60) { L = nl; R = nr; } else outs.push([a, b]);
    }
    const zn = Math.max(1 / ratio, Math.min(z0max, W / (R - L + 60)));
    // where the frame will sit: as near the speaker as the kept bodies allow
    const vwn = W / zn;
    const lo0 = R - vwn / 2 + 20, hi0 = L + vwn / 2 - 20;
    const ncx0 = lo0 <= hi0 ? Math.max(lo0, Math.min(hi0, cx)) : (L + R) / 2;
    if (Math.abs(zn - zmax) < 1e-3 && Math.abs(ncx0 - ccx) < 1) break;
    zmax = zn; ccx = ncx0;
  }
  const vw = W / zmax, vwW = W / (zmax * ratio);
  // centre: as close to the speaker as the kept bodies allow
  const lo = R - vw / 2 + 20, hi = L + vw / 2 - 20;
  let ncx = lo <= hi ? Math.max(lo, Math.min(hi, cx)) : (L + R) / 2;
  for (const [a, b] of outs) {
    if (a > ncx) ncx = Math.min(ncx, a - vwW / 2 - 24);
    else ncx = Math.max(ncx, b + vwW / 2 + 24);
  }
  const k = zmax / z0max;
  return { cx: ncx, z0: z0 * k, z1: z1 * k };
};

const camBase = (shot: typeof SHOTS[0], sc: Scene, f: number) => {
  const len = shot.f1 - shot.f0;
  const k = ease((f - shot.f0) / Math.max(1, len - 1));
  const cam = shot.act?.cam ?? {};
  let cx = W / 2, cy = H / 2, z0 = 1.0, z1 = 1.07;
  const chars = (sc.chars ?? []).filter((c) => RIGS[c.who]); // characters without a rig yet are left out
  const followWho = cam.follow ?? null;
  const sp = chars.find((c) => c.who === (followWho ?? cam.spk ?? shot.who)); // spk: frame a listener like a speaker
  let focus = cam.focus ?? shot.focus;
  if (sc.still) {
    if (focus === "center") { z0 = 1.1; z1 = 1.2; cy = H * 0.46; }
  } else if (sp && (followWho || (focus !== "wide" && !cam.cx))) {
    const unit = uOf(sc, sp);
    const rig = RIGS[sp.who];
    const hy = sp.y - unit * (rig?.height ?? 1) * 0.86;
    z0 = 1.42; z1 = 1.55;
    if (cam.z0) { z0 = cam.z0; z1 = cam.z1; }
    const ps = pose(sp.who, f, (shot as any).pl ?? shot, uOf(sc, sp));
    cx = (shot.act?.x?.[sp.who] ?? sp.x) + ps.dx;
    if (!followWho) ({ cx, z0, z1 } = frameAround(shot, sc, sp.who, cx, z0, z1));
    cy = hy + 0.17 * H / z1;
    focus = followWho ? "follow" : "speaker";
  } else if (focus === "center") {
    z0 = 1.14; z1 = 1.24;
    if (cam.z0) { z0 = cam.z0; z1 = cam.z1; }
    if (sc.wide) { cx = sc.wide[0]; cy = sc.wide[1]; }
    if (sp && !cam.cx) ({ cx, z0, z1 } = frameAround(shot, sc, sp.who, cx, z0, z1));
  } else if (sc.wide) { cx = sc.wide[0]; cy = sc.wide[1]; }
  if (cam.z0 && !(focus === "speaker" || focus === "center")) { z0 = cam.z0; z1 = cam.z1; }
  if (cam.cx) { cx = cam.cx; cy = cam.cy; }
  if (shot.idx % 2 === 1 && focus !== "wide" && focus !== "follow") [z0, z1] = [z1, z0];
  const punch = shot.punch ? 0.09 * Math.max(0, 1 - (f - shot.f0) / 6) : 0;
  const z = z0 + (z1 - z0) * k + punch;
  const drift = focus === "follow" ? 0 : (shot.idx % 3 ? 1 : -1) * 18 * (k - 0.5);
  const vw = W / z, vh = H / z;
  const vx = Math.max(0, Math.min(W - vw, cx + drift - vw / 2));
  const vy = Math.max(0, Math.min(H - vh, cy - vh / 2));
  return { z, vx, vy };
};

// Head room: the top of every character that is (mostly) in the view stays below the top edge.
// Worked out once per shot from its start, middle and end so the frame never jumps.
const HEADS = new Map<string, number>();
const headLimit = (shot: typeof SHOTS[0], sc: Scene) => {
  const hit = HEADS.get(shot.key);
  if (hit !== undefined) return hit;
  let lim = Infinity;
  if (!sc.still) {
    for (const q of [0.02, 0.5, 0.98]) {
      const f = Math.floor(shot.f0 + (shot.f1 - shot.f0 - 1) * q);
      const v = camBase(shot, sc, f);
      const vw = W / v.z;
      for (const c of sc.chars ?? []) {
        if (!RIGS[c.who] || (c.hide && c.who !== shot.act?.cam?.follow)) continue;
        const [a, b] = boxAt(shot, sc, c, f);
        const vis = Math.min(b, v.vx + vw) - Math.max(a, v.vx);
        if (vis < (b - a) * 0.35) continue;
        lim = Math.min(lim, c.y - uOf(sc, c) * RIGS[c.who].height);
      }
    }
  }
  HEADS.set(shot.key, lim);
  return lim;
};

export const camera = (shot: typeof SHOTS[0], sc: Scene, f: number) => {
  const v = camBase(shot, sc, f);
  const lim = headLimit(shot, sc);
  if (lim === Infinity) return v;
  const vh = H / v.z;
  // the plate image starts at yOff, so the view may rise above y=0 to make room
  const vy = Math.max(sc.yOff ?? -120, Math.min(v.vy, lim - 0.035 * vh));
  return { ...v, vy };
};

const Fade: React.FC<{ shot: typeof SHOTS[0]; f: number }> = ({ shot, f }) => {
  let o = 0, col = "white";
  const local = (f - shot.f0) / FPS, rem = (shot.f1 - f) / FPS;
  if (shot.fadeIn && local < shot.fadeIn[0]) { o = 1 - local / shot.fadeIn[0]; col = shot.fadeIn[1]; }
  if (shot.fadeOut && rem < shot.fadeOut[0]) { o = Math.max(o, 1 - rem / shot.fadeOut[0]); col = shot.fadeOut[1]; }
  const pa = shot.act?.plateAt;
  if (pa !== undefined) { const d = Math.abs(f - shot.f0 - pa); if (d < 4) { o = Math.max(o, 1 - d / 4); col = "white"; } }
  if (o <= 0) return null;
  return <AbsoluteFill style={{ background: col, opacity: o }} />;
};

export const Story: React.FC<{ at?: number; pick?: number[] }> = ({ at, pick }) => {
  const cur = useCurrentFrame();
  const f = pick ? pick[cur] : at !== undefined ? Math.floor(SHOTS[cur].f0 + (SHOTS[cur].f1 - SHOTS[cur].f0) * at) : cur;
  const line = SHOTS.find((s) => f >= s.f0 && f < s.f1) ?? SHOTS[SHOTS.length - 1];
  if (line.key === "outro") return <Outro f={f - line.f0} len={line.f1 - line.f0} {...(line.act?.outro as any)} />;
  // a line can be cut into several camera set-ups (cuts): each has its own staging (act.sc), still or camera,
  // while gestures, walks and lip-sync keep the line's timing (poseShot)
  const cut = line.cuts?.find((c) => f >= c.f0 && f < c.f1);
  const shot = cut ? { ...line, f0: cut.f0, f1: cut.f1, key: cut.key, idx: cut.idx, punch: !!cut.punch, act: { ...(line.act ?? {}), ...(cut.act ?? {}) } } : line;
  const poseShot = { ...line, act: shot.act };
  if (cut) (shot as any).pl = poseShot;
  const sc = SCENES[shot.act?.sc ?? shot.scene] ?? { still: true };
  const still: Still | undefined = shot.act?.still;
  if (still) return <StillShot shot={shot} line={line} sc={sc} st={still} f={f} />;
  const { z, vx, vy } = camera(shot, sc, f);
  const night = TINTS[sc.tint ?? (sc.night ? "night" : "")];
  const local = f - shot.f0;
  const act = shot.act ?? {};
  // a shot can show another plate (from its start, or from frame plateAt with a white flash)
  const plate = act.plate && (act.plateAt === undefined || local >= act.plateAt) ? act.plate : sc.plate;
  const props: Prop[] = [...(sc.props ?? []), ...(act.props ?? [])];
  const flies: Fly[] = act.fly ?? [];
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, transformOrigin: "0 0", transform: `scale(${z}) translate(${-vx}px, ${-vy}px)` }}>
        {sc.still ? (
          <Img src={staticFile(`stills/${shot.scene}.jpg`)} style={{ position: "absolute", left: 0, top: sc.yOff ?? -90, width: 1920, height: 1280 }} />
        ) : (
          <>
            <Img src={staticFile(`plates/${plate}.jpg`)} style={{ position: "absolute", left: 0, top: sc.yOff ?? -120, width: 1920, height: 1280 }} />
            {props.map((p, i) => {
              const P = PROPS[p.name];
              const h = (p.w / P.w) * P.h;
              const op = p.fadeIn !== undefined ? Math.max(0, Math.min(1, (local - p.fadeIn) / 10)) : 1;
              if (op <= 0) return null;
              return <Img key={i} src={staticFile(P.src)} style={{
                position: "absolute", left: p.x - p.w / 2, top: p.y - h, width: p.w, height: h, zIndex: p.z ?? 20, opacity: op,
                transform: `${p.flip ? "scaleX(-1)" : ""} rotate(${p.rot ?? 0}deg)`, filter: night,
              }} />;
            })}
            {flies.map((q, i) => {
              if (local < q.frames[0]) return null;
              const P = PROPS[q.name];
              const t = Math.min(1, (local - q.frames[0]) / Math.max(1, q.frames[1] - q.frames[0]));
              const x = q.from[0] + (q.to[0] - q.from[0]) * t;
              const y = q.from[1] + (q.to[1] - q.from[1]) * t - (q.arc ?? 200) * 4 * t * (1 - t);
              const h = (q.w / P.w) * P.h;
              return <Img key={`fly${i}`} src={staticFile(P.src)} style={{
                position: "absolute", left: x - q.w / 2, top: y - h / 2, width: q.w, height: h, zIndex: q.z ?? 40,
                transform: `rotate(${(q.spin ?? 360) * t}deg)`, filter: night,
              }} />;
            })}
            {(sc.chars ?? []).map((c) => {
              if (!RIGS[c.who]) return null;
              const ps = pose(c.who, f, poseShot, uOf(sc, c));
              const rig = RIGS[ps.rig] ?? RIGS[c.who];
              const ri = shot.act?.rise?.[c.who]; // [dy0, dy1, t0, t1]: rises from behind something (frames from the cut start)
              const dy = (ri ? ri[0] + (ri[1] - ri[0]) * ease((local - ri[2]) / Math.max(1, ri[3] - ri[2])) : 0)
                + (c.float ? c.float * Math.sin((f / FPS) * 2 * Math.PI / 2.8) : 0);
              const holds = [...(sc.holds?.[c.who] ?? []), ...(shot.act?.holds?.[c.who] ?? [])];
              // a walker / runner always faces the way it moves (never walks backwards)
              const facing = (ps.walkDir ? (ps.walkDir > 0 ? "r" : "l") : (shot.act?.facing?.[c.who] ?? c.facing)) as "l" | "r";
              // rise[4] = scene y below which the rising figure is cut away (the ground line behind the
              // wall it rises from), so no robe/feet show under the wall while it is still low
              const clipY = ri && ri.length > 4 ? ri[4] : null;
              const clip = clipY !== null
                ? `polygon(-4000px -4000px, 6000px -4000px, 6000px ${clipY}px, -4000px ${clipY}px)` : undefined;
              return (
                <div key={c.who} style={{ position: "absolute", left: 0, top: 0, zIndex: c.z ?? 10, clipPath: clip }}>
                  <Puppet rig={rig} x={(shot.act?.x?.[c.who] ?? c.x) + ps.dx} y={c.y + dy} unit={uOf(sc, c)} facing={facing} pose={ps} holds={holds} filter={night} />
                </div>
              );
            })}
            {(sc.fg ?? []).map((g, i) => (
              <Img key={`fg${i}`} src={staticFile(g.src)} style={{ position: "absolute", left: 0, top: sc.yOff ?? -120, width: 1920, height: 1280, zIndex: g.z }} />
            ))}
          </>
        )}
      </div>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 62%, rgba(0,0,0,0.28) 100%)" }} />
      <Fade shot={line} f={f} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- stills: est_*, insert_*, cu_*, title
const StillShot: React.FC<{ shot: typeof SHOTS[0]; line: typeof SHOTS[0]; sc: Scene; st: Still; f: number }> = ({ shot, line, sc, st, f }) => {
  const len = shot.f1 - shot.f0, local = f - shot.f0;
  const k = ease(local / Math.max(1, len - 1));
  const punch = shot.punch ? 0.12 * Math.max(0, 1 - local / 7) : 0;
  const z = (st.z0 ?? 1.0) + ((st.z1 ?? 1.1) - (st.z0 ?? 1.0)) * k + punch;
  const vw = W / z, vh = H / z;
  const night = TINTS[st.tint ?? sc.tint ?? (sc.night ? "night" : "")];
  const fl = st.flicker ? 1 + 0.10 * Math.sin(f * 1.7) * Math.sin(f * 0.53 + 1) + 0.05 * Math.sin(f * 4.1) : 1;
  let inner: React.ReactNode;
  if (st.cu) {
    // close-up head: blurred plate behind, the figure on one side, a slow breath
    const vx = Math.max(0, Math.min(W - vw, (st.cx ?? 0.5) * W - vw / 2));
    const vy = Math.max(0, Math.min(H - vh, (st.cy ?? 0.4) * H - vh / 2));
    const br = 1 + 0.007 * Math.sin((f / FPS) * 2 * Math.PI / 3.6);
    const fh = 1350, fw = fh * 2 / 3;
    inner = (
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, transformOrigin: "0 0", transform: `scale(${z}) translate(${-vx}px, ${-vy}px)` }}>
        <Img src={staticFile(`plates/${st.bg ?? sc.plate}.jpg`)} style={{ position: "absolute", left: -60, top: -160, width: 2040, height: 1360, filter: `blur(9px) ${night ?? ""} brightness(0.85)` }} />
        <Img src={staticFile(`cu/${st.img}.png`)} style={{ position: "absolute", left: (st.x ?? 0.5) * W - fw / 2, top: H - fh + 170, width: fw, height: fh,
          transformOrigin: "50% 100%", transform: `${st.flip ? "scaleX(-1) " : ""}scaleY(${br})`, filter: night }} />
      </div>
    );
  } else {
    const src = st.title ? "stills/title_art.jpg" : `stills/${st.img}.jpg`;
    const vx = Math.max(0, Math.min(W - vw, (st.cx ?? 0.5) * W - vw / 2));
    const vy = Math.max(-100, Math.min(1180 - vh, (st.cy ?? 0.5) * 1280 - 100 - vh / 2));
    inner = (
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, transformOrigin: "0 0", transform: `scale(${z}) translate(${-vx}px, ${-vy}px)` }}>
        <Img src={staticFile(src)} style={{ position: "absolute", left: 0, top: -100, width: 1920, height: 1280, filter: `${st.tint ? TINTS[st.tint] ?? "" : ""} brightness(${fl})` }} />
      </div>
    );
  }
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {inner}
      {st.title && <TitleText f={local} />}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 58%, rgba(0,0,0,0.34) 100%)" }} />
      <Fade shot={line} f={f} />
    </AbsoluteFill>
  );
};

const TitleText: React.FC<{ f: number }> = ({ f }) => {
  const a = ease(f / 10), b = ease((f - 12) / 12);
  const s = 0.8 + 0.2 * a + 0.025 * ease(f / 100);
  return (
    <AbsoluteFill style={{ alignItems: "center", fontFamily: "Nirmala UI, sans-serif" }}>
      <div style={{ marginTop: 70, transform: `scale(${s})`, opacity: a, fontSize: 150, fontWeight: 700, color: "#FFE810",
        WebkitTextStroke: "7px #400A20", paintOrder: "stroke fill",
        textShadow: "0 0 26px rgba(200,24,26,0.9), 0 0 60px rgba(60,255,120,0.35), 0 8px 0 #400A20" }}>{data.title}</div>
      <div style={{ marginTop: 6, opacity: b, fontSize: 54, fontWeight: 700, color: "#fff", WebkitTextStroke: "3px #400A20",
        paintOrder: "stroke fill", textShadow: "0 0 18px rgba(0,0,0,0.9)" }}>{data.tagline}</div>
    </AbsoluteFill>
  );
};
