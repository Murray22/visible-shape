// Palette, fonts, timing helpers. Colour is used only where it means something (see RULES.md).
export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;
export const DURATION_S = 59.0;
export const DURATION_FRAMES = Math.round(DURATION_S * FPS);

export const C = {
  bg: '#0E1115',
  panel: '#14181E',
  panelEdge: '#252C35',
  text: '#EEF1F4',
  muted: '#9AA5B1',
  faint: '#5B6672',
  player: '#C5CDD6',
  // the four measured quantities: each has one fixed colour, used for nothing else
  truth: '#FFFFFF',
  visible: '#FF6B3D',
  fill: '#4DA3FF',
  estimate: '#2EE6A6',
} as const;

export const SANS = '"IBM Plex Sans", sans-serif';
export const MONO = '"IBM Plex Mono", monospace';
// Numbers: Plex Sans semibold with tabular figures (the mono face spaces the decimal point too widely).
export const NUM = {fontFamily: SANS, fontWeight: 600, fontVariantNumeric: 'tabular-nums'} as const;

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const ramp = (t: number, t0: number, t1: number) => clamp01((t - t0) / (t1 - t0));
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
export const easeOutCubic = (p: number) => 1 - Math.pow(1 - p, 3);
export const easeInCubic = (p: number) => p * p * p;
export const easeInOutCubic = (p: number) =>
  p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
export const easeOutBack = (p: number) => {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2);
};
