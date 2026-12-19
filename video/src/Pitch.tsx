/**
 * Pitch.tsx: an SVG football pitch in metres (origin at the centre, +x to the right).
 *
 * Copied from GameVibe's game-explorer prototype (game-lab/game-explorer/src/components/Pitch.tsx),
 * which is Steve Murray's own code, reused here under this repository's MIT licence.
 * Changes from the original: the colours are props (a flat neutral surface instead of the green
 * gradient, so colour stays reserved for the measured lines), the viewBox and an optional
 * transform on the drawing group can be set (the video draws the pitch rotated, own goal at the
 * bottom), and the Tailwind class default is replaced by an inline style.
 */
import type {CSSProperties, ReactNode, Ref} from 'react';

interface Props {
  length: number;
  width: number;
  children?: ReactNode;
  svgRef?: Ref<SVGSVGElement>;
  testId?: string;
  className?: string;
  style?: CSSProperties;
  /** Override the viewBox (in the drawing's own, post-transform coordinates). */
  viewBox?: string;
  /** SVG transform applied to the whole drawing including children, e.g. "rotate(-90)". */
  transform?: string;
  surround?: string;
  grass?: string;
  line?: string;
  onMouseLeave?: () => void;
}

/** A pitch in metres: viewBox is (-L/2, -W/2, L, W), origin at the centre, +x to the right. */
export function Pitch({
  length: L,
  width: W,
  children,
  svgRef,
  testId,
  className,
  style,
  viewBox,
  transform,
  surround = '#07201a',
  grass = '#0e3b2c',
  line = 'rgba(255,255,255,0.38)',
  onMouseLeave,
}: Props) {
  const hx = L / 2;
  const hy = W / 2;
  const boxD = 16.5,
    boxW = 40.32;
  const sixD = 5.5,
    sixW = 18.32;
  const spot = 11;
  const goalW = 7.32;
  // penalty arc: radius 9.15 around the spot, the part outside the box
  const arcDy = Math.sqrt(9.15 ** 2 - (boxD - spot) ** 2);
  const stroke = {stroke: line, strokeWidth: 0.22, fill: 'none'} as const;

  const end = (sgn: 1 | -1) => (
    <g key={sgn}>
      <rect x={sgn === 1 ? hx - boxD : -hx} y={-boxW / 2} width={boxD} height={boxW} {...stroke} />
      <rect x={sgn === 1 ? hx - sixD : -hx} y={-sixW / 2} width={sixD} height={sixW} {...stroke} />
      <circle cx={sgn * (hx - spot)} cy={0} r={0.35} fill={line} />
      <path
        d={`M ${sgn * (hx - boxD)} ${-arcDy} A 9.15 9.15 0 0 ${sgn === 1 ? 0 : 1} ${sgn * (hx - boxD)} ${arcDy}`}
        {...stroke}
      />
      {/* goal mouth, drawn just outside the byline */}
      <rect
        x={sgn === 1 ? hx : -hx - 1.6}
        y={-goalW / 2}
        width={1.6}
        height={goalW}
        stroke={line}
        strokeWidth={0.3}
        fill="none"
      />
    </g>
  );

  return (
    <svg
      ref={svgRef}
      data-testid={testId}
      viewBox={viewBox ?? `${-hx - 2} ${-hy - 2} ${L + 4} ${W + 4}`}
      className={className}
      style={style ?? {width: '100%', height: 'auto', display: 'block'}}
      preserveAspectRatio="xMidYMid meet"
      onMouseLeave={onMouseLeave}
    >
      <g transform={transform}>
        <rect x={-hx - 40} y={-hy - 40} width={L + 80} height={W + 80} fill={surround} />
        <rect x={-hx} y={-hy} width={L} height={W} fill={grass} />
        {Array.from({length: 10}, (_, i) => (
          <rect
            key={i}
            x={-hx + (i * L) / 10}
            y={-hy}
            width={L / 10}
            height={W}
            fill={i % 2 ? 'rgba(255,255,255,0.018)' : 'transparent'}
          />
        ))}
        <rect x={-hx} y={-hy} width={L} height={W} {...stroke} strokeWidth={0.3} />
        <line x1={0} y1={-hy} x2={0} y2={hy} {...stroke} />
        <circle cx={0} cy={0} r={9.15} {...stroke} />
        <circle cx={0} cy={0} r={0.35} fill={line} />
        {end(1)}
        {end(-1)}
        {children}
      </g>
    </svg>
  );
}
