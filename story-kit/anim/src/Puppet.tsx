import React from "react";
import { Img, staticFile } from "remotion";
import type { Pose } from "./anim";

export type Joint = { r: number; fill: string; z: number };
export type RigPart = {
  name: string; img: string; x: number; y: number; w: number; h: number; pivot: number[]; parent: string | null; z: number;
  joint?: Joint; filter?: string | null; offset?: number[];
  half?: string; // armpit filler: turns by a fraction of the angle of part `half`
  follow?: number; // fraction of the `half` angle (default 0.5; fan copies use 0.33 / 0.67)
};
export type Sprite = { x: number; y: number; w: number; h: number; keepHead?: boolean;
  hand?: { part: string; x: number; y: number; z: number; w?: number } };
type NeckBox = { x: number; y: number; w: number; h: number; collar?: boolean };
export type Rig = {
  name: string; w: number; h: number; top: number; foot: number[]; height: number; kind: string; outline: string;
  parts: RigPart[]; poses?: Record<string, Sprite>; heads?: Record<string, Sprite>;
  face: { eyes?: number[][]; mouth?: number[]; skinColor?: string; side?: boolean };
  walk?: { heel: number[]; toe: number[]; type?: string };
  neck?: NeckBox & { heads?: Record<string, NeckBox> };
};
// sp: where the prop sits while a drawn pose sprite is shown, per pose: [x, bottom y, width] in rig px
// (part "none" = the prop is only held in those sprites)
export type Hold = { part: string; src: string; x: number; y: number; w: number; rot?: number; z?: number; upright?: boolean; hang?: boolean;
  sp?: Record<string, number[]> };

const OUTLINE_T = 6;
const rot = (p: number[], a: number) => `translate(${p[0]}px,${p[1]}px) rotate(${a}deg) translate(${-p[0]}px,${-p[1]}px)`;

const Mouth: React.FC<{ m: number[]; shape: number; skin: string; side?: boolean }> = ({ m, shape, skin, side }) => {
  if (!shape) return null;
  // m = [cx, cy, w] or [cx, cy, w, patchCx, patchCy, patchRx, patchRy, drop]: the optional
  // extras give the skin patch its own ellipse (to cover drawn lips exactly) and the jaw drop factor.
  const [cx, cy, w] = m;
  const dims: Record<number, [number, number]> = { 1: [0.36, 0.15], 2: [0.42, 0.28], 3: [0.48, 0.40], 4: [0.28, 0.32] };
  let [rx, ry] = dims[shape].map((v) => v * w);
  if (side) rx *= 0.62;
  const ox = side ? cx - rx * 0.35 : cx;
  const oy = cy + ry * (m.length > 7 ? m[7] : 0.45);
  const id = `mc${Math.round(cx)}_${Math.round(cy)}`;
  const patch = m.length > 6 ? m.slice(3, 7) : [cx, cy + w * 0.06, w * (side ? 0.5 : 0.66), w * 0.24];
  return (
    <g>
      <ellipse cx={patch[0]} cy={patch[1]} rx={patch[2]} ry={patch[3]} fill={skin} />
      <clipPath id={id}><ellipse cx={ox} cy={oy} rx={rx} ry={ry} /></clipPath>
      <ellipse cx={ox} cy={oy} rx={rx} ry={ry} fill="#5b1616" />
      <g clipPath={`url(#${id})`}>
        {shape === 3 && <rect x={ox - rx} y={oy - ry} width={rx * 2} height={ry * 0.42} fill="#fbfbf4" />}
        <ellipse cx={ox} cy={oy + ry * 0.75} rx={rx * 0.7} ry={ry * 0.55} fill="#e0676a" />
      </g>
      <ellipse cx={ox} cy={oy} rx={rx} ry={ry} fill="none" stroke="#2a0f0c" strokeWidth={Math.max(3, w * 0.07)} />
    </g>
  );
};

const Lids: React.FC<{ eyes: number[][]; skin: string }> = ({ eyes, skin }) => (
  <g>
    {eyes.map(([cx, cy, rx, ry], i) => (
      <g key={i}>
        <ellipse cx={cx} cy={cy} rx={rx * 1.25} ry={ry * 1.18} fill={skin} />
        <path d={`M ${cx - rx * 1.1} ${cy + ry * 0.1} Q ${cx} ${cy + ry * 0.75} ${cx + rx * 1.1} ${cy + ry * 0.1}`}
          stroke="#1d1310" strokeWidth={Math.max(4, rx * 0.28)} fill="none" strokeLinecap="round" />
      </g>
    ))}
  </g>
);

const layer = (tf: string, z: number, opacity = 1): React.CSSProperties => ({
  position: "absolute", left: 0, top: 0, transformOrigin: "0 0", transform: tf, zIndex: z, opacity,
});

export const Puppet: React.FC<{
  rig: Rig; x: number; y: number; unit: number; facing: "l" | "r"; pose: Pose; holds?: Hold[]; shadow?: boolean;
  filter?: string;
}> = ({ rig, x, y, unit, facing, pose, holds = [], shadow = true, filter }) => {
  const figH = rig.foot[1] - rig.top;
  const s = (unit * rig.height) / figH;
  const fx = rig.foot[0];
  const flip = facing === "l";
  const sq = pose.squash ?? 1;
  const outer = `translate(${x - fx * s}px, ${y - rig.foot[1] * s}px) scale(${s})` +
    ` translate(${fx}px,0px) scaleX(${(flip ? -1 : 1) * sq}) translate(${-fx}px,0px)`;
  const byName: Record<string, RigPart> = {};
  rig.parts.forEach((p) => (byName[p.name] = p));
  const tf: Record<string, string> = {};
  const T = (n: string): string => {
    if (tf[n] !== undefined) return tf[n];
    const p = byName[n];
    const ang = p.half ? (p.follow ?? 0.5) * (pose.angles[p.half] ?? 0) : (pose.angles[n] ?? 0);
    const own = rot(p.pivot, ang);
    const sh = pose.shift[n];
    const off = (p.offset ? `translate(${p.offset[0]}px,${p.offset[1]}px)` : "") + (sh ? ` translate(${sh[0]}px,${sh[1]}px)` : "");
    const base = p.parent ? T(p.parent) : `translate(${pose.rootX}px, ${pose.rootY + pose.bob}px)`;
    tf[n] = `${base} ${off} ${own}`;
    return tf[n];
  };
  // side-view thighs hang from the body at the hip: never a ring there (a hip joint must not show behind the seat)
  const isHip = (p: RigPart) => rig.kind === "side" && p.parent === "torso" && p.name.startsWith("thigh");
  const chainAngle = (n: string | null): number => (n ? (pose.angles[n] ?? 0) + chainAngle(byName[n]?.parent ?? null) : 0);
  const head = byName.head;
  const skin = rig.face.skinColor ?? "#e8a878";
  const spr = pose.sprite && rig.poses?.[pose.sprite] ? rig.poses[pose.sprite] : null;
  const mix = spr ? pose.mix : 0;
  // sprite on top fades in first, then the rig body under it fades out: coverage never drops
  // clean switch (no half-transparent overlap of drawn pose and rig = no ghost arms / 4 arms)
  const sprOp = mix >= 0.5 ? 1 : 0;
  const rigOp = 1 - sprOp;
  const headOp = spr?.keepHead ? rigOp : 1;
  const hv = pose.head && rig.heads?.[pose.head] ? rig.heads[pose.head] : null;
  const headImg = hv ? { src: `rigs/${rig.name}/head_${pose.head}.png`, ...hv } : head ? { src: `rigs/${rig.name}/head.png`, ...head } : null;
  const nv = hv && pose.head ? rig.neck?.heads?.[pose.head] : null;
  const neck = nv ? { src: `rigs/${rig.name}/neck_${pose.head}.png`, ...nv }
    : rig.neck && !hv ? { src: `rigs/${rig.name}/neck.png`, ...rig.neck } : null;
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: rig.w, height: rig.h, transformOrigin: "0 0", transform: outer, filter }}>
      {shadow && (
        <div style={{
          position: "absolute", left: fx - 230 + pose.rootX, top: rig.foot[1] - 40, width: 460, height: 80, borderRadius: "50%",
          background: "radial-gradient(closest-side, rgba(0,0,0,0.32), rgba(0,0,0,0))",
        }} />
      )}
      {/* side-view hips (scripts/rig_cut2.py "hip"/"seat"): the seat is on the torso and the thigh is only the leg,
          with a hidden extension under the torso, so a thigh needs no clip and no hip ring */}
      {rigOp > 0 && rig.parts.map((p) => p.name === "head" ? null : (
        <div key={p.name} style={layer(T(p.name), p.z, rigOp)}>
          <Img src={staticFile(`rigs/${rig.name}/${p.img}.png`)} style={{
            position: "absolute", left: p.x, top: p.y, width: p.w, height: p.h, filter: p.filter ?? undefined,
          }} />
        </div>
      ))}
      {rigOp > 0 && rig.parts.filter((p) => p.joint && p.parent && !isHip(p)).map((p) => (
        <svg key={`j${p.name}`} width={rig.w} height={rig.h} style={{ ...layer(T(p.parent as string), p.joint!.z, rigOp), overflow: "visible" }}>
          <circle cx={p.pivot[0] + (p.offset?.[0] ?? 0)} cy={p.pivot[1] + (p.offset?.[1] ?? 0)} r={p.joint!.r - OUTLINE_T / 2}
            fill={p.joint!.fill} stroke={rig.outline} strokeWidth={OUTLINE_T} style={{ filter: p.filter ?? undefined }} />
        </svg>
      ))}
      {neck && head && headOp > 0 && (
        // neck stub (scripts/make_necks.py): hangs from the head's cut and turns with the head, but sits behind
        // the body (and any pose sprite), so it only shows inside the wedge a tilted head opens at the cut
        <div style={layer(T("head"), 45, headOp)}>
          <Img src={staticFile(neck.src)} style={{ position: "absolute", left: neck.x, top: neck.y, width: neck.w, height: neck.h }} />
        </div>
      )}
      {neck?.collar && headImg && headOp > 0 && (
        // shoulder bits (towel, shirt collar, chain) that the straight head cut caught: they stay on the body
        <div style={layer(T("torso"), 51, headOp)}>
          <Img src={staticFile(neck.src.replace("/neck", "/collar"))} style={{ position: "absolute", left: headImg.x, top: headImg.y, width: headImg.w, height: headImg.h }} />
        </div>
      )}
      {spr && sprOp > 0 && (
        <div style={layer(T("torso"), byName.torso.z, sprOp)}>
          <Img src={staticFile(`rigs/${rig.name}/pose_${pose.sprite}.png`)} style={{ position: "absolute", left: spr.x, top: spr.y, width: spr.w, height: spr.h }} />
        </div>
      )}
      {head && headImg && headOp > 0 && (
        <div style={layer(T("head"), head.z, headOp)}>
          <Img src={staticFile(headImg.src)} style={{ position: "absolute", left: headImg.x, top: headImg.y, width: headImg.w, height: headImg.h }} />
          <div style={{
            position: "absolute", left: 0, top: 0, width: rig.w, height: rig.h,
            WebkitMaskImage: `url(${staticFile(headImg.src)})`, maskImage: `url(${staticFile(headImg.src)})`,
            WebkitMaskPosition: `${headImg.x}px ${headImg.y}px`, maskPosition: `${headImg.x}px ${headImg.y}px`,
            WebkitMaskSize: `${headImg.w}px ${headImg.h}px`, maskSize: `${headImg.w}px ${headImg.h}px`,
            WebkitMaskRepeat: "no-repeat", maskRepeat: "no-repeat",
          }}>
            <svg width={rig.w} height={rig.h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
              {rig.face.mouth && <Mouth m={rig.face.mouth} shape={pose.mouth} skin={skin} side={rig.face.side} />}
              {pose.blink && rig.face.eyes && <Lids eyes={rig.face.eyes} skin={skin} />}
            </svg>
          </div>
        </div>
      )}
      {spr?.hand && sprOp > 0 && holds.filter((h) => h.part === spr.hand!.part).map((h, i) => (
        <div key={`sh${i}`} style={layer(T("torso"), spr.hand!.z, sprOp)}>
          <Img src={staticFile(h.src)} style={{
            position: "absolute", left: spr.hand!.x - (spr.hand!.w ?? h.w) / 2, top: spr.hand!.y, width: spr.hand!.w ?? h.w,
            transform: "translateY(-100%)",
          }} />
        </div>
      ))}
      {spr && sprOp > 0 && holds.filter((h) => h.sp?.[pose.sprite as string]).map((h, i) => {
        const [hx, hy, hw] = h.sp![pose.sprite as string];
        return (
          <div key={`sp${i}`} style={layer(T("torso"), h.z ?? 58, sprOp)}>
            <Img src={staticFile(h.src)} style={{ position: "absolute", left: hx - hw / 2, top: hy, width: hw, transform: "translateY(-100%)" }} />
          </div>
        );
      })}
      {holds.map((h, i) => byName[h.part] ? (
        <div key={`h${i}`} style={layer(T(h.part), h.z ?? (byName[h.part]?.z ?? 0) + 1, rigOp)}>
          <Img src={staticFile(h.src)} style={{
            // hang: y is the handle at the top (a lantern hanging from the hand), turned about that point
            position: "absolute", left: h.x - h.w / 2, top: h.y, width: h.w, transformOrigin: h.hang ? "50% 0" : "50% 100%",
            transform: `${h.hang ? "" : "translateY(-100%) "}rotate(${(h.rot ?? 0) - (h.upright === false ? 0 : chainAngle(h.part))}deg)`,
          }} />
        </div>
      ) : null)}
    </div>
  );
};
