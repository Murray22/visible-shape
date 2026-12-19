// The 3-minute cut's new panels: what the camera catches, five camera views, the big misses, the explorer.
// Same rules as the one-minute scenes (RULES.md): the frame is a function of t, colour only for the four lines,
// numbers appear when a movement ends, and every number is a CLAIMS.md value.
import React from 'react';
import {Img, staticFile} from 'remotion';
import {Pitch} from '../Pitch';
import {C, SANS, easeInCubic, easeInOutCubic, easeOutBack, easeOutCubic, ramp} from '../theme';
import {LH, frame, players} from '../data';
import {T3} from '../timeline3';
import {PANEL, Label} from './PitchScene';
import {InfoCard, Pill, StatBlock} from './Chrome';
import masksJson from '../../public/data/video_masks.json';

const masks = (masksJson as unknown as {masks: {display_xy: [number, number][]; hidden_ids: number[]}[]}).masks;

const Text: React.FC<{x: number; y: number; size: number; color?: string; weight?: number; w?: number; num?: boolean; children: React.ReactNode}> = ({
  x,
  y,
  size,
  color = C.text,
  weight = 600,
  w,
  num,
  children,
}) => (
  <div
    className="pt"
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: w,
      fontFamily: SANS,
      fontWeight: weight,
      fontVariantNumeric: num ? 'tabular-nums' : undefined,
      fontSize: size,
      color,
      lineHeight: 1.15,
      whiteSpace: w ? 'normal' : 'nowrap',
    }}
  >
    {children}
  </div>
);

// ---------------------------------------------------------------- what the camera catches
const COV = [
  {share: 0.63, shown: '63.0%', text: 'of player-frames in play are detected', win: T3.covBar1, y: 230},
  {share: 0.161, shown: '16.1%', text: 'of defending frames show all ten outfield defenders', win: T3.covBar2, y: 560},
] as const;
const TRACK_W = 1000;

export const CoverageScene: React.FC<{t: number}> = ({t}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Text x={48} y={40} size={46}>
      What the camera catches
    </Text>
    <Text x={48} y={98} size={32} color={C.muted} weight={400}>
      broadcast tracking, 20 A-League matches
    </Text>
    {COV.map((r) => {
      const p = easeInOutCubic(ramp(t, r.win[0], r.win[1]));
      if (t < r.win[0]) return null;
      return (
        <React.Fragment key={r.shown}>
          <div style={{position: 'absolute', left: 48, top: r.y + 150, width: TRACK_W, height: 48, background: C.panelEdge}} />
          <div style={{position: 'absolute', left: 48, top: r.y + 150, width: TRACK_W * r.share * p, height: 48, background: C.player}} />
          {t >= r.win[1] && (
            <Text x={48} y={r.y} size={92} num>
              {r.shown}
            </Text>
          )}
          {t >= r.win[1] && (
            <Text x={48} y={r.y + 220} size={34} color={C.muted} weight={400} w={TRACK_W}>
              {r.text}
            </Text>
          )}
        </React.Fragment>
      );
    })}
  </div>
);

// ---------------------------------------------------------------- five camera views over one full-view frame
const VIEW = {x0: -29.8, y0: 2, w: 59.6, h: 52}; // as PitchScene: rotated, own goal at the bottom
const R = 1.2;
const aToX = (a: number) => a - 52;

export const MasksScene: React.FC<{t: number}> = ({t}) => {
  const truthOn = easeOutCubic(ramp(t, T3.masksTruth, T3.masksTruth + 0.6));
  // which view is showing, and where it is in its drop / hold / lift
  const k = Math.floor((t - T3.cycle0) / T3.cyclePer);
  const local = t - T3.cycle0 - k * T3.cyclePer;
  const active = t >= T3.cycle0 && k >= 0 && k < masks.length;
  let offset = 90;
  let hiddenIds: number[] = [];
  let ringP = 0;
  if (active) {
    if (local < 0.35) offset = 90 * (1 - easeOutCubic(local / 0.35));
    else if (local < 1.55) {
      offset = 0;
      hiddenIds = masks[k].hidden_ids;
      ringP = easeOutBack(ramp(local, 0.35, 0.6));
    } else offset = 90 * easeInCubic(ramp(local, 1.55, 1.9));
  }
  const poly = active ? masks[k].display_xy : null;
  const path = poly ? poly.map((p, i) => `${i ? 'L' : 'M'} ${p[0]} ${p[1]}`).join(' ') + ' Z' : '';
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <Pitch
        length={104}
        width={68}
        viewBox={`${VIEW.x0} ${VIEW.y0} ${VIEW.w} ${VIEW.h}`}
        transform="rotate(-90)"
        surround={C.panel}
        grass="#171D24"
        line="rgba(255,255,255,0.22)"
        style={{position: 'absolute', left: 0, top: 0, width: PANEL.w, height: PANEL.h, display: 'block'}}
      >
        {truthOn > 0 && (
          <line x1={aToX(LH.truth)} y1={-35} x2={aToX(LH.truth)} y2={-35 + 70 * truthOn} stroke={C.truth} strokeWidth={0.34} />
        )}
        {poly && (
          <g transform={`translate(${offset} 0)`}>
            <path d={`M -90 -70 H 90 V 70 H -90 Z ${path}`} fill="rgba(8,10,14,0.55)" fillRule="evenodd" />
            <path d={path} fill="none" stroke="#E4E9EF" strokeWidth={0.28} strokeLinejoin="round" />
          </g>
        )}
        {players.map((p) =>
          hiddenIds.includes(p.player_id) ? (
            <circle key={p.player_id} cx={p.x} cy={p.y} r={R * (0.6 + 0.4 * ringP)} fill="none" stroke={C.player} strokeWidth={0.3} strokeDasharray="0.55 0.5" />
          ) : (
            <circle key={p.player_id} cx={p.x} cy={p.y} r={R} fill={C.player} stroke={C.panel} strokeWidth={0.15} />
          ),
        )}
        <circle cx={frame.ball.x} cy={frame.ball.y} r={0.7} fill="#FFFFFF" stroke={C.panel} strokeWidth={0.15} />
      </Pitch>
      {t >= T3.masksTruth + 0.6 && <Label a={LH.truth + 2.7} b={-26.3} text="true" color={C.truth} size={42} />}
      {/* which of the five views: pips, no numbers */}
      {t >= T3.cycle0 && (
        <div className="pt" style={{position: 'absolute', left: 48, top: 40, display: 'flex', gap: 14}}>
          {masks.map((_, i) => (
            <div
              key={i}
              style={{width: 26, height: 26, borderRadius: 13, border: `3px solid ${C.faint}`, boxSizing: 'border-box', background: i <= Math.min(k, masks.length - 1) ? C.player : 'transparent'}}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export const MasksChrome: React.FC<{t: number}> = ({t}) => (
  <>
    <StatBlock t={t} y={60} big="101,367" text="full-view frames: all ten defenders detected" tin={T3.statFull} tout={T3.statFullOut} />
    <InfoCard t={t} y={330} title="Camera views from other matches" text="five per frame, ball within 3 m of the same spot" tin={T3.viewsCard} tout={T3.masksOut} />
    <StatBlock t={t} y={60} big="2.1" text="defenders hidden per frame, on average" tin={T3.statHidden} tout={T3.masksOut} />
  </>
);

// ---------------------------------------------------------------- big misses (error tails, post hoc)
// Share of held-out (frame, camera view) pairs whose line height is off by more than 10 m, simulated camera views:
// 0.1464 / 0.0309 / 0.0022 (CLAIMS.md "Big misses (error tails)", POST HOC, descriptive). Same layout as the RMSE bars.
const TAILS = [
  {key: 'V', label: 'Visible only', share: 14.64, shown: '14.6%', color: C.visible, win: T3.tailsV, y: 250},
  {key: 'F', label: 'Fill-in', share: 3.09, shown: '3.1%', color: C.fill, win: T3.tailsF, y: 460},
  {key: 'E', label: 'Estimator', share: 0.22, shown: '0.2%', color: C.estimate, win: T3.tailsE, y: 670},
] as const;
const TAIL_PX_PER_PCT = 50;

export const TailsScene: React.FC<{t: number}> = ({t}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Text x={48} y={36} size={46}>
      Off by more than 10 m
    </Text>
    <div style={{position: 'absolute', left: 560, top: 42}}>
      <Pill text="checked afterwards" />
    </div>
    <Text x={48} y={94} size={32} color={C.muted} weight={400}>
      share of held-out frames, simulated camera views
    </Text>
    {TAILS.map((b) => {
      const p = easeInOutCubic(ramp(t, b.win[0], b.win[1]));
      const w = b.share * TAIL_PX_PER_PCT * p;
      if (t < b.win[0]) return null;
      return (
        <React.Fragment key={b.key}>
          <Text x={48} y={b.y} size={40}>
            {b.label}
          </Text>
          <div style={{position: 'absolute', left: 48, top: b.y + 54, width: w, height: 56, background: b.color}} />
          {t >= b.win[1] && (
            <Text x={48 + w + 22} y={b.y + 47} size={54} color={b.color} num>
              {b.shown}
            </Text>
          )}
        </React.Fragment>
      );
    })}
  </div>
);

// ---------------------------------------------------------------- the explorer
// The whole 1440-px page shrunk into the panel was unreadable at video size (judges' note, 2026-12-11), so the panel
// shows one column of it: the line readout, the frame stepper and "This frame" (page pixels x 553 to 1360, y 190 to 775
// of explorer/out/explorer_1440x900.png, a full-page screenshot 1440 x 1134), enlarged 1.3x. If the explorer layout
// changes, re-measure CROP against a fresh screenshot.
const IMG = {w: 1440, h: 1134};
const CROP = {x: 553, y: 190, w: 807, h: 585};
const ZOOM = 1.3;

export const ExplorerScene: React.FC<{t: number}> = ({t}) => {
  const z = 1 + 0.04 * easeInOutCubic(ramp(t, T3.explorerZoom[0], T3.explorerZoom[1]));
  const w = CROP.w * ZOOM;
  const h = CROP.h * ZOOM;
  return (
    <div style={{position: 'absolute', inset: 0, background: C.bg}}>
      <div
        style={{position: 'absolute', left: (PANEL.w - w) / 2, top: (PANEL.h - h) / 2, width: w, height: h, overflow: 'hidden', transform: `scale(${z})`, transformOrigin: '50% 50%'}}
      >
        <Img
          src={staticFile('data/explorer_1440x900.png')}
          style={{position: 'absolute', left: -CROP.x * ZOOM, top: -CROP.y * ZOOM, width: IMG.w * ZOOM, height: IMG.h * ZOOM, maxWidth: 'none'}}
        />
      </div>
    </div>
  );
};

export const ExplorerChrome: React.FC<{t: number; url: string}> = ({t, url}) => (
  <>
    <InfoCard t={t} y={60} title="Code and an interactive explorer" text={url === '' ? 'Link below' : url} tin={T3.codeCard} tout={null} height={130} />
    <InfoCard t={t} y={230} title="Open source" text="the code rebuilds every number from the open data" tin={T3.openCard} tout={null} height={130} />
  </>
);
