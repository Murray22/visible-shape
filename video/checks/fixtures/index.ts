// Fixture compositions for the sensors' own tests: each planted defect must make its sensor fail.
import React, {useEffect} from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame} from 'remotion';

const label = (style: React.CSSProperties, text: string) =>
  React.createElement('div', {style: {position: 'absolute', fontFamily: 'sans-serif', fontSize: 60, whiteSpace: 'nowrap', color: '#fff', ...style}}, text);

const Clean: React.FC = () =>
  React.createElement(AbsoluteFill, {style: {background: '#000'}}, label({left: 100, top: 100}, 'Line 6.6 m'), label({left: 100, top: 300}, 'Fill-in 3.6 m'));

// a planted overlapping label
const Overlap: React.FC = () =>
  React.createElement(AbsoluteFill, {style: {background: '#000'}}, label({left: 100, top: 100}, 'Visible only 6.6 m'), label({left: 160, top: 120}, 'Estimator 2.0 m'));

// a planted label running off the frame
const Outside: React.FC = () =>
  React.createElement(AbsoluteFill, {style: {background: '#000'}}, label({left: 1700, top: 100}, 'Label past the right edge'));

// a planted runtime error
const Boom: React.FC = () => {
  useEffect(() => {
    setTimeout(() => {
      throw new Error('planted runtime error');
    }, 0);
  }, []);
  return React.createElement(AbsoluteFill, {style: {background: '#000'}}, label({left: 100, top: 100}, 'Line 6.6 m'));
};

// a planted fake number (not in CLAIMS.md)
const FakeNumber: React.FC = () =>
  React.createElement(AbsoluteFill, {style: {background: '#000'}}, label({left: 100, top: 100}, 'The line is off by 4.37 m'));

// overlapping boxes where one is completely covered by an opaque panel: not visible, must not count
const Covered: React.FC = () => {
  const f = useCurrentFrame();
  return React.createElement(
    AbsoluteFill,
    {style: {background: '#000'}},
    label({left: 100, top: 100}, `Hidden text ${f}`),
    React.createElement('div', {style: {position: 'absolute', left: 60, top: 60, width: 900, height: 200, background: '#222'}}),
    label({left: 100, top: 400}, 'Visible text'),
  );
};

// a planted card clipped mid-wipe: the number 28.0 m is cut in half by a clip-path
const ClippedCard: React.FC = () =>
  React.createElement(
    AbsoluteFill,
    {style: {background: '#000'}},
    React.createElement('div', {style: {position: 'absolute', left: 100, top: 100, width: 400, height: 100, clipPath: 'inset(0 85% 0 0)'}}, label({left: 0, top: 0}, '28.0 m')),
  );

// a planted label cut by an overflow-hidden container
const ClippedOverflow: React.FC = () =>
  React.createElement(
    AbsoluteFill,
    {style: {background: '#000'}},
    React.createElement('div', {style: {position: 'absolute', left: 100, top: 100, width: 150, height: 100, overflow: 'hidden'}}, label({left: 0, top: 0}, 'Visible only 6.6 m')),
  );

// clipped on frame 7 only: every-5th-frame sampling misses it, a per-frame window catches it
const BriefClip: React.FC = () => {
  const f = useCurrentFrame();
  return React.createElement(
    AbsoluteFill,
    {style: {background: '#000'}},
    React.createElement('div', {style: {position: 'absolute', left: 100, top: 100, width: 400, height: 100, clipPath: f === 7 ? 'inset(0 85% 0 0)' : 'none'}}, label({left: 0, top: 0}, '28.0 m')),
  );
};

// the whole card fading out, nothing clipped: must read zero
const WholeCard: React.FC = () => {
  const f = useCurrentFrame();
  return React.createElement(
    AbsoluteFill,
    {style: {background: '#000'}},
    React.createElement('div', {style: {position: 'absolute', left: 100, top: 100, width: 400, height: 100, opacity: 1 - f / 40, clipPath: 'inset(0 0% 0 0)', overflow: 'hidden'}}, label({left: 0, top: 0}, '28.0 m')),
  );
};

const Root: React.FC = () =>
  React.createElement(
    React.Fragment,
    null,
    React.createElement(Composition, {id: 'Clean', component: Clean, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'Overlap', component: Overlap, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'Outside', component: Outside, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'Boom', component: Boom, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'FakeNumber', component: FakeNumber, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'Covered', component: Covered, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'ClippedCard', component: ClippedCard, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'ClippedOverflow', component: ClippedOverflow, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'BriefClip', component: BriefClip, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    React.createElement(Composition, {id: 'WholeCard', component: WholeCard, durationInFrames: 30, fps: 30, width: 1920, height: 1080}),
    // 61 s at 30 fps
    React.createElement(Composition, {id: 'TooLong', component: Clean, durationInFrames: 61 * 30, fps: 30, width: 1920, height: 1080}),
  );

registerRoot(Root);
