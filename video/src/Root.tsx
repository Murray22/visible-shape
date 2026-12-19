import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import {Video3} from './Video3';
import {DURATION3_S} from './timeline3';
import {DURATION_FRAMES, FPS, HEIGHT, WIDTH} from './theme';

export const Root: React.FC = () => (
  <>
    <Composition id="Main" component={Video} durationInFrames={DURATION_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Main3" component={Video3} durationInFrames={Math.round(DURATION3_S * FPS)} fps={FPS} width={WIDTH} height={HEIGHT} />
  </>
);
