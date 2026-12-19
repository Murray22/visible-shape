/**
 * Pitch.tsx: an SVG football pitch in metres, drawn with the own goal at the bottom.
 *
 * Adapted from GameVibe's game-explorer prototype (game-lab/game-explorer/src/components/Pitch.tsx),
 * which is Steve Murray's own code, reused here under this repository's MIT licence.
 * Changes from the original: the markings are drawn rotated by -90 degrees (own goal at the bottom, so
 * a line height is a horizontal line), the grass is a flat neutral slate so colour stays reserved for the
 * measured lines, the Tailwind classes are replaced by CSS, and children are drawn in screen-aligned
 * coordinates (x = lateral metres from the centre line, y = metres below the centre spot, so a point at
 * height a above the own goal line has y = L/2 - a).
 */
import type { ReactNode } from 'react'

interface Props {
  length: number
  width: number
  children?: ReactNode
}

const LINE = 'rgba(255,255,255,0.34)'

export function Pitch({ length: L, width: W, children }: Props) {
  const hx = L / 2
  const hy = W / 2
  const boxD = 16.5, boxW = 40.32
  const sixD = 5.5, sixW = 18.32
  const spot = 11
  const goalW = 7.32
  const arcDy = Math.sqrt(9.15 ** 2 - (boxD - spot) ** 2)
  const stroke = { stroke: LINE, strokeWidth: 0.22, fill: 'none' } as const

  const end = (sgn: 1 | -1) => (
    <g key={sgn}>
      <rect x={sgn === 1 ? hx - boxD : -hx} y={-boxW / 2} width={boxD} height={boxW} {...stroke} />
      <rect x={sgn === 1 ? hx - sixD : -hx} y={-sixW / 2} width={sixD} height={sixW} {...stroke} />
      <circle cx={sgn * (hx - spot)} cy={0} r={0.35} fill={LINE} />
      <path
        d={`M ${sgn * (hx - boxD)} ${-arcDy} A 9.15 9.15 0 0 ${sgn === 1 ? 0 : 1} ${sgn * (hx - boxD)} ${arcDy}`}
        {...stroke}
      />
      <rect x={sgn === 1 ? hx : -hx - 1.6} y={-goalW / 2} width={1.6} height={goalW}
            stroke="rgba(255,255,255,0.55)" strokeWidth={0.3} fill="rgba(255,255,255,0.05)" />
    </g>
  )

  return (
    <svg
      data-testid="pitch"
      viewBox={`${-hy - 2} ${-hx - 2} ${W + 4} ${L + 4}`}
      className="pitch-svg"
      style={{ aspectRatio: `${W + 4} / ${L + 4}` }}
      preserveAspectRatio="xMidYMid meet"
      role="img"
      aria-label="Football pitch, own goal at the bottom"
    >
      <rect x={-hy - 2} y={-hx - 2} width={W + 4} height={L + 4} rx={1.5} fill="#0b0e12" />
      <g transform="rotate(-90)">
        <rect data-testid="pitch-bounds" x={-hx} y={-hy} width={L} height={W} fill="#171c23" />
        {Array.from({ length: 10 }, (_, i) => (
          <rect key={i} x={-hx + (i * L) / 10} y={-hy} width={L / 10} height={W}
                fill={i % 2 ? 'rgba(255,255,255,0.02)' : 'transparent'} />
        ))}
        <rect x={-hx} y={-hy} width={L} height={W} {...stroke} strokeWidth={0.3} />
        <line x1={0} y1={-hy} x2={0} y2={hy} {...stroke} />
        <circle cx={0} cy={0} r={9.15} {...stroke} />
        <circle cx={0} cy={0} r={0.35} fill={LINE} />
        {end(1)}
        {end(-1)}
      </g>
      {children}
    </svg>
  )
}
