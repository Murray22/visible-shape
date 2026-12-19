// The 3-minute cut. Old stretches replay the one-minute composition's layers at a mapped time; new panels are drawn
// in the same panel box. A cut wipes the new panel's graphics in over the previous panel (frozen at its end, text
// hidden); panel text and the right-hand column arrive after the wipe and leave before the next cut, so no text is
// ever partly clipped (the layout sensor checks this every frame around each cut).
import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame} from 'remotion';
import {NARRATION3} from './audio3';
import {C, FPS, easeInOutCubic, easeOutCubic, ramp} from './theme';
import {REPO_URL} from './config';
import {frame as frameData} from './data';
import {SEGS, SEGMENTS3, Seg} from './timeline3';
import {OldChrome, OldPanels, stampAt, useFonts} from './Video';
import {PANEL} from './scenes/PitchScene';
import {Caption, Stamp} from './scenes/Chrome';
import {CoverageScene, ExplorerChrome, ExplorerScene, MasksChrome, MasksScene, TailsScene} from './scenes/NewScenes';

const STAMP_FRAME = `A-League 2024/25, match ${frameData.match_id}, frame ${frameData.frame}`;
const NEW_STAMP = {coverage: '20 matches, 13 teams', masks: STAMP_FRAME, tails: '20 matches, each held out in turn', explorer: STAMP_FRAME} as const;

const isCut = (s: Seg) => s.k === 'new' || !!s.cut;
const oldT = (s: Extract<Seg, {k: 'old'}>, t: number) => (s.b > s.a ? s.x + ((s.y - s.x) * Math.min(Math.max(t - s.a, 0), s.b - s.a)) / (s.b - s.a) : s.x);
export const segIndexAt = (t: number) => {
  const i = SEGS.findIndex((s) => t >= s.a && t < s.b);
  return i === -1 ? SEGS.length - 1 : i;
};

const NewBody: React.FC<{id: string; t: number}> = ({id, t}) =>
  id === 'coverage' ? <CoverageScene t={t} /> : id === 'masks' ? <MasksScene t={t} /> : id === 'tails' ? <TailsScene t={t} /> : <ExplorerScene t={t} />;

/** The panel of one stretch at time t. Old stretches draw their own panel boxes; new ones get the same box here. */
const PanelOf: React.FC<{s: Seg; t: number; textMul: number}> = ({s, t, textMul}) => {
  if (s.k === 'old') return <OldPanels t={oldT(s, t)} textMul={textMul} stamps={false} />;
  return (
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
          '--ta': textMul,
        } as React.CSSProperties
      }
    >
      <NewBody id={s.id} t={t} />
    </div>
  );
};

const ChromeOf: React.FC<{s: Seg; t: number}> = ({s, t}) => {
  if (s.k === 'old') {
    const ot = oldT(s, t);
    const st = stampAt(ot);
    return (
      <>
        <OldChrome t={ot} />
        {st && <Stamp text={st} />}
      </>
    );
  }
  return (
    <>
      {s.id === 'masks' && <MasksChrome t={t} />}
      {s.id === 'explorer' && <ExplorerChrome t={t} url={REPO_URL} />}
      <Stamp text={NEW_STAMP[s.id]} />
    </>
  );
};

export const Video3: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  useFonts();
  const i = segIndexAt(t);
  const cur = SEGS[i];
  const prev = SEGS[i - 1];
  const next = SEGS[i + 1];
  const cutIn = isCut(cur) && i > 0;
  const nextCut = !!next && isCut(next);
  const wipe = cutIn ? easeInOutCubic(ramp(t, cur.a, cur.a + 0.5)) : 1;
  const textIn = cutIn ? ramp(t, cur.a + 0.5, cur.a + 0.8) : 1;
  const textOut = nextCut ? 1 - ramp(t, cur.b - 0.5, cur.b - 0.3) : 1;
  // the right-hand column: absent during the wipe, slides in after it, whole column fades before the next cut
  const chromeOn = !cutIn || t >= cur.a + 0.5;
  const chromeDx = cutIn ? -40 * (1 - easeOutCubic(ramp(t, cur.a + 0.5, cur.a + 0.8))) : 0;
  const chromeOp = nextCut ? 1 - ramp(t, cur.b - 0.5, cur.b - 0.3) : 1;
  const clipRight = 1920 - (PANEL.x + PANEL.w * wipe);
  return (
    <AbsoluteFill style={{background: C.bg}}>
      <style>{'.pt{opacity:var(--ta,1)}'}</style>
      {NARRATION3 && <Audio src={staticFile(NARRATION3.file)} trimBefore={Math.round(NARRATION3.trimBefore * FPS)} />}
      {cutIn && wipe < 1 && prev && <PanelOf s={prev} t={prev.b - 1e-6} textMul={0} />}
      <div style={{position: 'absolute', inset: 0, clipPath: wipe >= 1 ? 'none' : `inset(0 ${clipRight}px 0 0)`}}>
        <PanelOf s={cur} t={t} textMul={textIn * textOut} />
      </div>
      {chromeOn && chromeOp > 0 && (
        <div style={{position: 'absolute', inset: 0, transform: `translateX(${chromeDx}px)`, opacity: chromeOp}}>
          <ChromeOf s={cur} t={t} />
        </div>
      )}
      <Caption t={t} segments={SEGMENTS3} />
    </AbsoluteFill>
  );
};
