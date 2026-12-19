import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, useCurrentFrame} from 'remotion';
import {C, FPS, SANS, easeInOutCubic, ramp} from './theme';
import {FONT_LOADS} from './fonts';
import {TL} from './timeline';
import {REPO_URL} from './config';
import {LH, fmt1, fmtSigned1, frame as frameData} from './data';
import {PANEL, PitchScene} from './scenes/PitchScene';
import {BarsScene, TeamsScene, ThirdsScene} from './scenes/Charts';
import {Caption, InfoCard, Pill, RIGHT, Row, RowSpec, StatBlock, Stamp, slideX} from './scenes/Chrome';

const ROWS: RowSpec[] = [
  {y: 56, label: 'True line', color: C.truth, value: `${fmt1(LH.truth)} m`, windows: [[TL.rowTruth, TL.rowsOut]]},
  {
    y: 191,
    label: 'Visible only',
    color: C.visible,
    value: `${fmt1(LH.V)} m`,
    error: `${fmtSigned1(frameData.line_error_vs_truth.V)} m`,
    windows: [
      [TL.rowVisible1, TL.rowVisible1Out],
      [TL.rowVisible2, TL.rowsOut],
    ],
  },
  {
    y: 326,
    label: 'Fill-in',
    color: C.fill,
    value: `${fmt1(LH.F)} m`,
    error: `${fmtSigned1(frameData.line_error_vs_truth.F)} m`,
    windows: [[TL.rowFill, TL.rowsOut]],
  },
  {
    y: 461,
    label: 'Estimate',
    color: C.estimate,
    value: `${fmt1(LH.E)} m`,
    error: `${fmtSigned1(frameData.line_error_vs_truth.E)} m`,
    windows: [[TL.rowEstimate, TL.rowsOut]],
  },
];

// team-level rows (CLAIMS.md media rows, post hoc): RMSE of the team means against the true team means, and r
const TEAM_ROWS: RowSpec[] = [
  {y: 170, label: 'Visible only', color: C.visible, value: '3.5 m', windows: [[TL.teamRowV, TL.cardsOutTeams]]},
  {y: 312, label: 'Fill-in', color: C.fill, value: '0.5 m', windows: [[TL.teamRowF, TL.cardsOutTeams]]},
  {y: 454, label: 'Estimate', color: C.estimate, value: '0.3 m', windows: [[TL.teamRowE, TL.cardsOutTeams]]},
];

const STAMP_FRAME = `A-League 2024/25, match ${frameData.match_id}, frame ${frameData.frame}`;
const PANELS = [
  {id: 'pitch', start: 0, stamp: STAMP_FRAME},
  {id: 'bars', start: TL.bars, stamp: '20 matches, 13 teams'},
  {id: 'teams', start: TL.teams, stamp: '20 matches, 13 teams'},
  {id: 'limits', start: TL.limits, stamp: '20 matches, 13 teams'},
  {id: 'closing', start: TL.closing, stamp: STAMP_FRAME},
] as const;

const panelBody = (id: string, t: number) => {
  switch (id) {
    case 'bars':
      return <BarsScene t={t} />;
    case 'teams':
      return <TeamsScene t={t} />;
    case 'limits':
      return <ThirdsScene t={t} />;
    default:
      return <PitchScene t={t} />;
  }
};

const TeamHeader: React.FC<{t: number}> = ({t}) => {
  const m = slideX(t, TL.teamRowV, TL.cardsOutTeams);
  if (m === null) return null;
  return (
    <div style={{position: 'absolute', left: RIGHT.x + m.dx, top: 56, width: RIGHT.w, height: 100, opacity: m.op}}>
      <div style={{fontFamily: SANS, fontSize: 34, color: C.muted, lineHeight: 1.1, whiteSpace: 'nowrap'}}>Error of 13 team averages (RMSE)</div>
      <div style={{position: 'absolute', left: 0, top: 52}}>
        <Pill text="post hoc" />
      </div>
      <div style={{position: 'absolute', left: 190, top: 58, fontFamily: SANS, fontSize: 30, color: C.muted, whiteSpace: 'nowrap', lineHeight: 1.1}}>
        simulated camera views
      </div>
    </div>
  );
};

/** The panel layer (pitch, bars, teams, limits, closing) at time t. textMul scales panel text (0 hides it). */
export const OldPanels: React.FC<{t: number; textMul?: number; stamps?: boolean}> = ({t, textMul = 1, stamps = true}) => (
  <>
    {PANELS.map((p, i) => {
      const next = PANELS[i + 1];
      if (t < p.start) return null;
      if (next && t >= next.start + TL.wipe) return null;
      // graphics wipe in; text is cleared before a wipe and returns after it, so no text is ever partly hidden
      const reveal = i === 0 ? 1 : easeInOutCubic(ramp(t, p.start, p.start + TL.wipe));
      const textIn = i === 0 ? 1 : ramp(t, p.start + TL.wipe, p.start + TL.wipe + 0.3);
      const textOut = next ? 1 - ramp(t, next.start - 0.5, next.start - 0.3) : 1;
      return (
        <React.Fragment key={p.id}>
          <div
            style={
              {
                position: 'absolute',
                left: PANEL.x,
                top: PANEL.y,
                width: PANEL.w,
                height: PANEL.h,
                background: C.panel,
                border: `1px solid ${C.panelEdge}`,
                boxSizing: 'border-box',
                overflow: 'hidden',
                clipPath: reveal >= 1 ? 'none' : `inset(0 ${(1 - reveal) * 100}% 0 0)`,
                '--ta': textIn * textOut * textMul,
              } as React.CSSProperties
            }
          >
            {panelBody(p.id, t)}
          </div>
          {stamps && t >= p.start + TL.wipe / 2 && (!next || t < next.start + TL.wipe / 2) && <Stamp text={p.stamp} />}
        </React.Fragment>
      );
    })}
  </>
);

/** The source stamp shown at time t (the same rule OldPanels uses), or null. */
export const stampAt = (t: number): string | null => {
  let out: string | null = null;
  PANELS.forEach((p, i) => {
    const next = PANELS[i + 1];
    if (t >= p.start + TL.wipe / 2 && (!next || t < next.start + TL.wipe / 2)) out = p.stamp;
  });
  return out;
};

/** The right-hand column (readout rows, cards, stat blocks) at time t. */
export const OldChrome: React.FC<{t: number}> = ({t}) => (
  <>
    {ROWS.map((r) => (
      <Row key={r.label} t={t} spec={r} />
    ))}

    <InfoCard
      t={t}
      y={220}
      title="Line height"
      text="average distance of the four deepest defenders from their own goal line"
      tin={TL.defCard[0]}
      tout={TL.defCard[1] - 0.2}
      height={200}
    />
    <StatBlock t={t} y={330} big="54.7%" text="of centre-back player-frames are detected in play" tin={TL.statCard[0]} tout={TL.statCard[1] - 0.2} />

    <InfoCard t={t} y={60} color={C.visible} title="Visible only" text="the measure on the detected defenders" tin={TL.barV[0]} tout={TL.cardsOutBars} />
    <InfoCard t={t} y={220} color={C.fill} title="Fill-in" text="hidden defenders at their role's typical spot" tin={TL.barF[0]} tout={TL.cardsOutBars} />
    <InfoCard t={t} y={380} color={C.estimate} title="Estimator" text="the fill-in plus a ridge correction" tin={TL.barE[0]} tout={TL.cardsOutBars} />

    <TeamHeader t={t} />
    {TEAM_ROWS.map((r) => (
      <Row key={r.label} t={t} spec={r} />
    ))}

    <StatBlock t={t} y={60} big="2.3 m" text="lower error than the fill-in in the middle third" tin={TL.statMiddle} tout={TL.cardsOutLimits} />
    <StatBlock t={t} y={320} big="No gain" text="in the own third: no better than the fill-in" tin={TL.statOwn} tout={TL.cardsOutLimits} />

    <InfoCard
      t={t}
      y={60}
      title="Code and an interactive explorer"
      text={REPO_URL === '' ? 'Link below' : REPO_URL}
      tin={TL.codeCard}
      tout={null}
      height={130}
    />
  </>
);

/** Waits for the bundled fonts before the first frame renders. */
export const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(FONT_LOADS.map((f) => document.fonts.load(f)))
      .then(() => continueRender(handle))
      .catch((e) => {
        throw e;
      });
  }, [handle]);
};

export const Video: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  useFonts();
  return (
    <AbsoluteFill style={{background: C.bg}}>
      <style>{'.pt{opacity:var(--ta,1)}'}</style>
      <OldPanels t={t} />
      <OldChrome t={t} />
      <Caption t={t} />
    </AbsoluteFill>
  );
};
