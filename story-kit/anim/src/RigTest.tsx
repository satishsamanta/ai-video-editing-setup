import React from "react";
import { AbsoluteFill, getInputProps, useCurrentFrame } from "remotion";
import data from "./data.json";
import { Puppet, Rig } from "./Puppet";
import { pose, Pose, Shot } from "./anim";

const RIGS = data.rigs as unknown as Record<string, Rig>;
const FRONT = Object.keys(RIGS).filter((n) => !n.startsWith("side_")).slice(0, 7);
// side rigs on the walk frames; pick others with --props='{"walkers":["boy","man"]}'
const WALKERS: string[] = (getInputProps() as { walkers?: string[] }).walkers ?? FRONT.filter((n) => RIGS[`side_${n}`]).slice(0, 3);
const PER = Math.floor(24 / Math.max(1, WALKERS.length)); // walk frames per rig (24 frames in all)
const SETS: Record<string, number>[] = [
  {},
  { armF: 45, foreF: 60, handF: 35, armB: -45, foreB: -60, handB: -35 },
  { armF: -45, foreF: -115, handF: -40, armB: 45, foreB: 115, handB: 40 },
  { armF: 45, foreF: -100, handF: 20, armB: -45, foreB: 100, handB: -20 },
  { armF: -30, foreF: 120, handF: 40, armB: -40, foreB: -120, handB: -40 },
  { armF: 20, foreF: -60, handF: -40, armB: -20, foreB: -70, handB: 40, head: 8, torso: -4 },
];
const base = (rig: string, angles: Record<string, number>, sprite: string | null = null): Pose => ({
  rig, angles, shift: {}, bob: 0, rootX: 0, rootY: 0, mouth: 0, blink: false, dx: 0, sprite, mix: 1, head: null, squash: 1,
});
const fake = (who: string, run: boolean): Shot => ({
  key: `test_${who}_${run}`, scene: "test", f0: 0, f1: 400, who: "x", text: "", idx: 0,
  act: { walk: { [who]: { from: 0, to: run ? 2600 : 2200, frames: [0, 100], run } } },
});

export const RigTest: React.FC = () => {
  const f = useCurrentFrame();
  const bg = "#cfe6c8";
  if (f < SETS.length) {
    return (
      <AbsoluteFill style={{ background: bg }}>
        {FRONT.map((n, i) => (
          <Puppet key={n} rig={RIGS[n]} x={140 + i * 275} y={1040} unit={880} facing="r" pose={base(n, SETS[f])} />
        ))}
      </AbsoluteFill>
    );
  }
  const k = f - SETS.length;
  if (!WALKERS.length) return <AbsoluteFill style={{ background: bg }} />; // no side rigs yet
  if (k < 24) {
    // walk cycle: PER phases per rig
    const who = WALKERS[Math.min(WALKERS.length - 1, Math.floor(k / PER))];
    const run = false;
    const shot = fake(who, run);
    return (
      <AbsoluteFill style={{ background: bg }}>
        <div style={{ position: "absolute", left: 0, top: 940, width: 1920, height: 4, background: "#456" }} />
        {Array.from({ length: 6 }).map((_, j) => {
          const fr = j * 3 + (k % PER) * Math.round(144 / PER);
          const ps = pose(who, fr, shot, 700);
          return <Puppet key={j} rig={RIGS[ps.rig]} x={150 + j * 300} y={940} unit={700} facing="r" pose={{ ...ps, dx: 0 }} />;
        })}
      </AbsoluteFill>
    );
  }
  // run cycle of the first walker
  const shot = fake(WALKERS[0], true);
  const k2 = k - 24;
  return (
    <AbsoluteFill style={{ background: bg }}>
      <div style={{ position: "absolute", left: 0, top: 940, width: 1920, height: 4, background: "#456" }} />
      {Array.from({ length: 6 }).map((_, j) => {
        const ps = pose(WALKERS[0], k2 * 6 + j * 2, shot, 700);
        return <Puppet key={j} rig={RIGS[ps.rig]} x={150 + j * 300} y={940} unit={700} facing="r" pose={{ ...ps, dx: 0 }} />;
      })}
    </AbsoluteFill>
  );
};
