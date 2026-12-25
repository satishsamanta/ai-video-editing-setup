// The ending after the last story line: a moral card, then a "Like • Subscribe • Share" end card with icons and a
// fade to black. Write your channel name in BRAND; an optional round logo goes in public/brand/ (set LOGO).
import React from "react";
import { AbsoluteFill, Img, staticFile, spring } from "remotion";

const FPS = 25;
const BRAND = { name: "Your Channel", handle: "@yourchannel" };
const LOGO: string | null = null; // e.g. "brand/logo.png"
const HI = "'Nirmala UI', 'Mangal', sans-serif";
const EN = "'Segoe UI', 'Arial', sans-serif";
const YELLOW = "#FFE810", RED = "#C8181A", SAFFRON = "#F57C1F", MAROON = "#400A20";
const cl = (x: number) => Math.max(0, Math.min(1, x));
const pop = (f: number, at: number, damping = 11) => spring({ frame: f - at, fps: FPS, config: { damping, stiffness: 170, mass: 0.7 } });

// ---------------------------------------------------------------- icons (plain SVG, no files)
const Thumb: React.FC<{ s: number }> = ({ s }) => (
  <svg width={s} height={s} viewBox="0 0 24 24"><path fill="#fff" d="M2 21h4V9H2v12zm20-11c0-1.1-.9-2-2-2h-6.3l1-4.6v-.3c0-.4-.2-.8-.4-1.1L13.2 1 6.6 7.6C6.2 7.9 6 8.4 6 9v10c0 1.1.9 2 2 2h9c.8 0 1.5-.5 1.8-1.2l3-7.1c.1-.2.2-.5.2-.7v-2z" /></svg>
);
const Play: React.FC<{ s: number }> = ({ s }) => (
  <svg width={s * 1.4} height={s} viewBox="0 0 28 20"><rect x="0" y="0" width="28" height="20" rx="5" fill="#fff" /><path d="M11 5.5v9l8-4.5z" fill={RED} /></svg>
);
const Bell: React.FC<{ s: number; rot: number }> = ({ s, rot }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ transform: `rotate(${rot}deg)`, transformOrigin: "50% 8%" }}>
    <path fill="#fff" d="M12 22c1.1 0 2-.9 2-2h-4c0 1.1.9 2 2 2zm6-6v-5c0-3.1-1.6-5.6-4.5-6.3V4c0-.8-.7-1.5-1.5-1.5S10.5 3.2 10.5 4v.7C7.6 5.4 6 7.9 6 11v5l-2 2v1h16v-1l-2-2z" />
  </svg>
);
const ShareArrow: React.FC<{ s: number }> = ({ s }) => (
  <svg width={s} height={s} viewBox="0 0 24 24"><path fill="#fff" d="M14 5V1l9 8-9 8v-4.1C8 12.9 4.1 15 1 20c1.2-6.5 4.8-13 13-15z" /></svg>
);

// ---------------------------------------------------------------- moral card
const Moral: React.FC<{ f: number; len: number; head: string; body: string }> = ({ f, len, head, body }) => {
  const zin = cl(f / 12), zout = cl((len - f) / 10);
  const h = pop(f, 6), b = pop(f, 22, 14);
  return (
    <AbsoluteFill style={{ background: "#000", opacity: Math.min(zin, zout) }}>
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, #8a2a12, #14030a)`, transform: `scale(${1 + f / len * 0.06})` }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(64,10,32,0.15) 30%, rgba(20,4,10,0.75) 100%)" }} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 34 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 40, transform: `translateY(${(1 - h) * -120}px) scale(${0.6 + 0.4 * h})`, opacity: cl(h * 1.5) }}>
          <div style={{ fontFamily: HI, fontWeight: 700, fontSize: 132, color: YELLOW, WebkitTextStroke: `5px ${MAROON}`, paintOrder: "stroke fill",
            textShadow: `0 0 26px rgba(200,24,26,0.9), 0 8px 0 ${MAROON}` }}>{head}</div>
        </div>
        <div style={{ width: 1100 * cl(h), height: 6, borderRadius: 3, background: `linear-gradient(90deg, transparent, ${SAFFRON}, transparent)` }} />
        <div style={{ fontFamily: HI, fontWeight: 700, fontSize: 104, color: "#FFF6E0", textShadow: "0 0 24px rgba(245,124,31,0.85), 0 5px 0 #2a0612",
          transform: `scale(${0.7 + 0.3 * b})`, opacity: cl(b * 1.4) }}>{body}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- end card
const Button: React.FC<{ f: number; at: number; bg: string; icon: React.ReactNode; label: string; press?: number; fg?: string }> = ({ f, at, bg, icon, label, press = 1, fg = "#fff" }) => {
  const p = pop(f, at, 9);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 22, padding: "26px 46px", borderRadius: 999, background: bg,
      boxShadow: "0 14px 0 rgba(0,0,0,0.35), 0 0 40px rgba(0,0,0,0.35)", transform: `translateY(${(1 - p) * 160}px) scale(${p * press})`, opacity: cl(p * 2) }}>
      {icon}
      <div style={{ fontFamily: EN, fontWeight: 800, fontSize: 66, color: fg, letterSpacing: 1 }}>{label}</div>
    </div>
  );
};

const EndCard: React.FC<{ f: number; len: number }> = ({ f, len }) => {
  const logo = pop(f, 0, 12);
  const name = pop(f, 8, 13);
  const click = 46; // the subscribe button gets "pressed" and the bell rings
  const press = f >= click && f < click + 8 ? 1 - 0.12 * Math.sin(((f - click) / 8) * Math.PI) : 1;
  const ring = f >= click + 4 ? 22 * Math.sin((f - click - 4) * 1.3) * Math.exp(-(f - click - 4) / 12) : 0;
  const dot = (i: number) => <span key={i} style={{ fontSize: 80, color: YELLOW, opacity: cl((f - 18 - i * 6) / 6), margin: "0 8px" }}>•</span>;
  const black = cl((f - (len - 25)) / 25); // last second: fade to black
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 38%, #8a2a12 0%, ${MAROON} 55%, #14030a 100%)` }}>
      {[...Array(14)].map((_, i) => { // drifting lantern lights
        const x = (i * 137) % 1920, y = 1080 - ((f * (1.2 + (i % 4) * 0.5) + i * 97) % 1250);
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: 14 + (i % 3) * 8, height: 14 + (i % 3) * 8, borderRadius: "50%",
          background: "rgba(255,200,80,0.7)", filter: "blur(3px)", opacity: 0.55 }} />;
      })}
      <AbsoluteFill style={{ alignItems: "center", flexDirection: "column", paddingTop: 70 }}>
        {LOGO && <Img src={staticFile(LOGO)} style={{ width: 330, height: 330, transform: `scale(${logo}) rotate(${(1 - logo) * -90}deg)`,
          filter: `drop-shadow(0 0 ${28 + 10 * Math.sin(f / 6)}px rgba(255,232,16,0.55))` }} />}
        <div style={{ marginTop: 14, fontFamily: EN, fontWeight: 900, fontSize: 92, color: YELLOW, WebkitTextStroke: `4px ${MAROON}`, paintOrder: "stroke fill",
          textShadow: `0 0 22px rgba(200,24,26,0.9), 0 6px 0 ${MAROON}`, opacity: cl(name * 1.5), transform: `translateY(${(1 - name) * 40}px)` }}>{BRAND.name}</div>
        <div style={{ fontFamily: EN, fontWeight: 600, fontSize: 42, color: "#FFE9C7", opacity: cl((f - 14) / 8) }}>{BRAND.handle}</div>
        <div style={{ display: "flex", gap: 46, marginTop: 64, alignItems: "center" }}>
          <Button f={f} at={18} bg="#1E88E5" icon={<Thumb s={70} />} label="Like" />
          {dot(0)}
          <Button f={f} at={26} bg={RED} press={press} icon={<><Play s={62} /><Bell s={62} rot={ring} /></>} label="Subscribe" />
          {dot(1)}
          <Button f={f} at={34} bg="#2E9E4F" icon={<ShareArrow s={68} />} label="Share" />
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "#000", opacity: black }} />
    </AbsoluteFill>
  );
};

export const Outro: React.FC<{ f: number; len: number; moral: string; moralLen: number }> = ({ f, len, moral, moralLen }) => {
  const [head, ...rest] = moral.split(":");
  const body = rest.join(":").trim();
  if (f < moralLen) return <Moral f={f} len={moralLen} head={body ? head.trim() : ""} body={body || moral} />;
  return <EndCard f={f - moralLen} len={len - moralLen} />;
};
