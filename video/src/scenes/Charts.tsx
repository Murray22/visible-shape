import React from 'react';
import {C, SANS, easeInOutCubic, easeOutBack, lerp, ramp} from '../theme';
import {TL} from '../timeline';
import {teams} from '../data';
import {Pitch} from '../Pitch';
import {Pill} from './Chrome';

const Text: React.FC<{
  x: number;
  y: number;
  size: number;
  color?: string;
  num?: boolean;
  weight?: number;
  children: React.ReactNode;
  w?: number;
}> = ({x, y, size, color = C.text, num, weight = 600, children, w}) => (
  <div
    className="pt"
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: w,
      fontFamily: SANS,
      fontVariantNumeric: num ? 'tabular-nums' : undefined,
      fontWeight: weight,
      fontSize: size,
      color,
      lineHeight: 1.15,
      whiteSpace: w ? 'normal' : 'nowrap',
    }}
  >
    {children}
  </div>
);

const PW = 1100; // panel size
const PH = 960;

// ---------------------------------------------------------------- bars: per-frame RMSE, Table 1
// Solid bars: simulated camera views (Table 1: 6.58 / 3.52 / 1.76). Lighter bars: the same rows reweighted to the real
// hidden-defender mix (post hoc: 5.70 / 3.42 / 1.86). Corrected run (2026-11-18 orientation fix).
const BARS = [
  {key: 'V', label: 'Visible only', sim: 6.58, simShown: '6.6 m', real: 5.7, realShown: '5.7 m', color: C.visible, win: TL.barV, rwin: TL.realV, y: 250},
  {key: 'F', label: 'Fill-in', sim: 3.52, simShown: '3.5 m', real: 3.42, realShown: '3.4 m', color: C.fill, win: TL.barF, rwin: TL.realF, y: 460},
  {key: 'E', label: 'Estimator', sim: 1.76, simShown: '1.8 m', real: 1.86, realShown: '1.9 m', color: C.estimate, win: TL.barE, rwin: TL.realE, y: 670},
] as const;
const BAR_PX_PER_M = 100;
const BAR_H = 56;

const Swatch: React.FC<{x: number; y: number; alpha: number; label: string}> = ({x, y, alpha, label}) => (
  <>
    <div style={{position: 'absolute', left: x, top: y + 6, width: 44, height: 24, background: C.muted, opacity: alpha}} />
    <Text x={x + 60} y={y} size={32} weight={400}>
      {label}
    </Text>
  </>
);

export const BarsScene: React.FC<{t: number}> = ({t}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Text x={48} y={36} size={46}>
      Line-height error per frame (RMSE)
    </Text>
    <Text x={48} y={94} size={32} color={C.muted} weight={400}>
      held-out matches, all test frames
    </Text>
    {t >= TL.barV[0] && <Swatch x={48} y={146} alpha={1} label="Simulated camera views" />}
    {t >= TL.legend2 && <Swatch x={48} y={190} alpha={0.4} label="Reweighted to real hidden counts (check added afterwards)" />}
    {BARS.map((b) => {
      const p = easeInOutCubic(ramp(t, b.win[0], b.win[1]));
      const pr = easeInOutCubic(ramp(t, b.rwin[0], b.rwin[1]));
      const w = b.sim * BAR_PX_PER_M * p;
      const wr = b.real * BAR_PX_PER_M * pr;
      return (
        <React.Fragment key={b.key}>
          {t >= b.win[0] && (
            <>
              <Text x={48} y={b.y} size={40}>
                {b.label}
              </Text>
              <div style={{position: 'absolute', left: 48, top: b.y + 54, width: w, height: BAR_H, background: b.color}} />
            </>
          )}
          {t >= b.win[1] && (
            <Text x={48 + w + 22} y={b.y + 47} size={54} color={b.color} num>
              {b.simShown}
            </Text>
          )}
          {t >= b.rwin[0] && (
            <div style={{position: 'absolute', left: 48, top: b.y + 130, width: wr, height: BAR_H, background: b.color, opacity: 0.4}} />
          )}
          {t >= b.rwin[1] && (
            <Text x={48 + wr + 22} y={b.y + 123} size={54} color={b.color} num>
              {b.realShown}
            </Text>
          )}
        </React.Fragment>
      );
    })}
    {t >= TL.barNote && (
      <Text x={48} y={900} size={30} color={C.muted} weight={400}>
        Each of the 20 matches is held out in turn.
      </Text>
    )}
  </div>
);

// ---------------------------------------------------------------- teams: mean line height, 13 teams
const X0 = 60;
const M0 = 18;
const PX_PER_M = 50;
const ROW0 = 236;
const ROW_DY = 51;
const xOf = (m: number) => X0 + (m - M0) * PX_PER_M;

const Legend: React.FC<{x: number; y: number; color: string; label: string; on: boolean}> = ({x, y, color, label, on}) =>
  on ? (
    <>
      <div style={{position: 'absolute', left: x, top: y + 8, width: 22, height: 22, borderRadius: 11, background: color}} />
      <Text x={x + 34} y={y} size={32} weight={400}>
        {label}
      </Text>
    </>
  ) : null;

export const TeamsScene: React.FC<{t: number}> = ({t}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Text x={48} y={40} size={46}>
      Mean line height by team
    </Text>
    {t >= TL.teams + TL.wipe + 0.2 && (
      <div style={{position: 'absolute', left: 700, top: 46}}>
        <Pill text="post hoc" />
      </div>
    )}
    <Legend x={48} y={116} color={C.truth} label="true" on />
    <Legend x={188} y={116} color={C.visible} label="visible only" on={t >= TL.teamV[0]} />
    <Legend x={450} y={116} color={C.fill} label="fill-in" on={t >= TL.teamF[0]} />
    <Legend x={630} y={116} color={C.estimate} label="estimate" on={t >= TL.teamE[0]} />
    <Text x={48} y={176} size={30} color={C.muted} weight={400}>
      13 teams, sorted by true height; simulated camera views
    </Text>
    <svg width={PW} height={PH} style={{position: 'absolute', left: 0, top: 0}}>
      {teams.map((tm, i) => {
        const y = ROW0 + i * ROW_DY;
        const pt = easeOutBack(ramp(t, TL.teamTruth + i * 0.05, TL.teamTruth + i * 0.05 + 0.25));
        const slide = (win: readonly [number, number]) => easeInOutCubic(ramp(t, win[0] + i * 0.03, win[1] + i * 0.03));
        const xt = xOf(tm.true_mean);
        const pv = slide(TL.teamV);
        const pf = slide(TL.teamF);
        const pe = slide(TL.teamE);
        const xv = lerp(xt, xOf(tm.V_mean), pv);
        const xf = lerp(xt, xOf(tm.F_mean), pf);
        const xe = lerp(xt, xOf(tm.E_mean), pe);
        return (
          <g key={tm.team_name}>
            <line x1={X0} y1={y} x2={PW - 60} y2={y} stroke={C.panelEdge} strokeWidth={1} />
            {pv > 0 && <line x1={xt} y1={y} x2={xv} y2={y} stroke={C.visible} strokeWidth={4} opacity={0.6} />}
            {pv > 0 && <circle cx={xv} cy={y} r={11} fill={C.visible} />}
            {pf > 0 && <circle cx={xf} cy={y} r={10} fill={C.fill} />}
            {pe > 0 && <circle cx={xe} cy={y} r={8} fill={C.estimate} stroke={C.panel} strokeWidth={2} />}
            {pt > 0 && <circle cx={xt} cy={y} r={4 * pt + 1} fill={C.truth} />}
          </g>
        );
      })}
    </svg>
  </div>
);

// ---------------------------------------------------------------- limits: thirds of the pitch
const TL_VIEW = {x0: -36, y0: -54, w: 72, h: 108};
const S2 = PH / TL_VIEW.h;
const PITCH_W = TL_VIEW.w * S2;
const PITCH_LEFT = 36;
const TEXT_X = PITCH_LEFT + PITCH_W + 40;
const THIRD = 104 / 3;

export const ThirdsScene: React.FC<{t: number}> = ({t}) => {
  const grow = (t0: number) => easeInOutCubic(ramp(t, t0, t0 + 0.6));
  const own = grow(TL.bandOwn);
  const mid = grow(TL.bandMiddle);
  const opp = grow(TL.bandOpp);
  const own0 = -52;
  const own1 = -52 + THIRD;
  const mid1 = -52 + 2 * THIRD;
  const opp1 = 52;
  const bandY = (x: number) => (-x - TL_VIEW.y0) * S2;
  const sub = {size: 34, color: C.muted, weight: 400, w: PW - TEXT_X - 24};
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <Pitch
        length={104}
        width={68}
        viewBox={`${TL_VIEW.x0} ${TL_VIEW.y0} ${TL_VIEW.w} ${TL_VIEW.h}`}
        transform="rotate(-90)"
        surround={C.panel}
        grass="#171D24"
        line="rgba(255,255,255,0.22)"
        style={{position: 'absolute', left: PITCH_LEFT, top: 0, width: PITCH_W, height: PH, display: 'block'}}
      >
        <defs>
          <pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="3" stroke="rgba(255,255,255,0.2)" strokeWidth="0.5" />
          </pattern>
        </defs>
        {own > 0 && <rect x={own0} y={-34} width={THIRD * own} height={68} fill="rgba(255,255,255,0.10)" />}
        {mid > 0 && <rect x={own1} y={-34} width={THIRD * mid} height={68} fill="rgba(77,163,255,0.0)" />}
        {opp > 0 && (
          <g>
            <rect x={mid1} y={-34} width={(opp1 - mid1) * opp} height={68} fill="rgba(14,17,21,0.55)" />
            <rect x={mid1} y={-34} width={(opp1 - mid1) * opp} height={68} fill="url(#hatch)" />
          </g>
        )}
      </Pitch>
      {own > 0.6 && (
        <>
          <Text x={TEXT_X} y={bandY(own1) + 40} size={44}>
            Own third
          </Text>
          <Text x={TEXT_X} y={bandY(own1) + 100} {...sub}>
            No better than the fill-in. Errors understated: masks hide 1.31 defenders, real frames 2.03.
          </Text>
        </>
      )}
      {mid > 0.6 && (
        <>
          <Text x={TEXT_X} y={bandY(mid1) + 40} size={44}>
            Middle third
          </Text>
          <Text x={TEXT_X} y={bandY(mid1) + 100} {...sub}>
            Where the estimator helps.
          </Text>
        </>
      )}
      {opp > 0.6 && (
        <>
          <Text x={TEXT_X} y={bandY(opp1) + 40} size={44}>
            Opponent third
          </Text>
          <Text x={TEXT_X} y={bandY(opp1) + 100} {...sub} color={C.text}>
            No ground truth. No claim.
          </Text>
        </>
      )}
    </div>
  );
};
