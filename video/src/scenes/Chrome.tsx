// Shared pieces: source stamp, readout rows, cards, captions, pills.
// Cards enter by sliding in 40 px and leave whole (a short fade of the entire card). Nothing is ever clipped,
// so no number is ever shown partly.
import React from 'react';
import {C, NUM, SANS, easeOutCubic, ramp} from '../theme';
import {SEGMENTS} from '../narration';

export const RIGHT = {x: 1200, w: 660};

export const Stamp: React.FC<{text: string}> = ({text}) => (
  <div
    className="pt"
    style={{position: 'absolute', left: RIGHT.x, top: 1010, fontFamily: SANS, fontSize: 26, color: C.muted, whiteSpace: 'nowrap'}}
  >
    {text}
  </div>
);

export const Pill: React.FC<{text: string}> = ({text}) => (
  <span
    className="pt"
    style={{
      display: 'inline-block',
      fontFamily: SANS,
      fontWeight: 600,
      fontSize: 32,
      color: C.muted,
      border: `2px solid ${C.faint}`,
      borderRadius: 999,
      padding: '4px 16px',
      lineHeight: 1.1,
      whiteSpace: 'nowrap',
    }}
  >
    {text}
  </span>
);

export interface Motion {
  dx: number;
  op: number;
}
/** Slide in (40 px, eased); leave as a whole card with a 0.2 s fade. Returns null when absent. */
export const slideX = (t: number, tin: number, tout: number | null): Motion | null => {
  if (t < tin) return null;
  const dx = -40 * (1 - easeOutCubic(ramp(t, tin, tin + 0.3)));
  let op = 1;
  if (tout !== null) {
    if (t >= tout + 0.2) return null;
    op = 1 - ramp(t, tout, tout + 0.2);
  }
  return {dx, op};
};

export interface RowSpec {
  y: number;
  label: string;
  color: string;
  value: string;
  error?: string;
  windows: [number, number | null][];
}

export const Row: React.FC<{t: number; spec: RowSpec}> = ({t, spec}) => {
  let m: Motion | null = null;
  for (const [tin, tout] of spec.windows) {
    const o = slideX(t, tin, tout);
    if (o !== null) m = o;
  }
  if (m === null) return null;
  return (
    <div style={{position: 'absolute', left: RIGHT.x + m.dx, top: spec.y, width: RIGHT.w, height: 130, opacity: m.op}}>
      <div style={{position: 'absolute', left: 0, top: 22, width: 56, height: 9, background: spec.color}} />
      <div style={{position: 'absolute', left: 80, top: 0, fontFamily: SANS, fontWeight: 600, fontSize: 40, color: C.text, lineHeight: 1.1, whiteSpace: 'nowrap'}}>
        {spec.label}
      </div>
      <div style={{position: 'absolute', left: 80, top: 56, ...NUM, fontSize: 58, color: spec.color, lineHeight: 1.1, whiteSpace: 'nowrap'}}>
        {spec.value}
      </div>
      {spec.error && (
        <div style={{position: 'absolute', left: 400, top: 66, ...NUM, fontSize: 44, color: spec.color, lineHeight: 1.1, whiteSpace: 'nowrap'}}>
          {spec.error}
        </div>
      )}
    </div>
  );
};

/** Swatch, name, one line of text. Used for method legends and the definition. */
export const InfoCard: React.FC<{
  t: number;
  y: number;
  color?: string;
  title: string;
  text: string;
  tin: number;
  tout: number | null;
  height?: number;
}> = ({t, y, color, title, text, tin, tout, height = 150}) => {
  const m = slideX(t, tin, tout);
  if (m === null) return null;
  return (
    <div style={{position: 'absolute', left: RIGHT.x + m.dx, top: y, width: RIGHT.w, height, opacity: m.op}}>
      {color && <div style={{position: 'absolute', left: 0, top: 20, width: 56, height: 9, background: color}} />}
      <div style={{position: 'absolute', left: color ? 80 : 0, top: 0, fontFamily: SANS, fontWeight: 600, fontSize: 42, color: C.text, lineHeight: 1.1, whiteSpace: 'nowrap'}}>
        {title}
      </div>
      <div style={{position: 'absolute', left: color ? 80 : 0, top: 58, width: color ? 580 : 660, fontFamily: SANS, fontSize: 34, color: C.muted, lineHeight: 1.25}}>
        {text}
      </div>
    </div>
  );
};

export const StatBlock: React.FC<{
  t: number;
  y: number;
  big: string;
  color?: string;
  text: string;
  pill?: string;
  tin: number;
  tout?: number | null;
}> = ({t, y, big, color = C.text, text, pill, tin, tout = null}) => {
  const m = slideX(t, tin, tout);
  if (m === null) return null;
  return (
    <div style={{position: 'absolute', left: RIGHT.x + m.dx, top: y, width: RIGHT.w, height: 250, opacity: m.op}}>
      <div style={{position: 'absolute', left: 0, top: 0, ...NUM, fontSize: 92, color, lineHeight: 1, whiteSpace: 'nowrap'}}>{big}</div>
      <div style={{position: 'absolute', left: 0, top: 128, width: RIGHT.w, fontFamily: SANS, fontSize: 34, color: C.muted, lineHeight: 1.25}}>
        {text}
      </div>
      {pill && (
        <div style={{position: 'absolute', left: 0, top: 206}}>
          <Pill text={pill} />
        </div>
      )}
    </div>
  );
};

export const Caption: React.FC<{t: number; segments?: typeof SEGMENTS}> = ({t, segments = SEGMENTS}) => {
  const seg = segments.find((s) => t >= s.start && t < s.end);
  if (!seg) return null;
  const p = easeOutCubic(ramp(t, seg.start, seg.start + 0.25));
  return (
    <div
      style={{
        position: 'absolute',
        left: RIGHT.x,
        top: 600,
        width: RIGHT.w,
        height: 400,
        borderLeft: `6px solid ${C.faint}`,
        paddingLeft: 26,
        boxSizing: 'border-box',
        transform: `translateY(${(1 - p) * 24}px)`,
      }}
    >
      <div style={{fontFamily: SANS, fontWeight: 400, fontSize: 44, lineHeight: 1.28, color: C.text}}>{seg.text}</div>
    </div>
  );
};
