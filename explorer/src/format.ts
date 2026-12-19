export const fmt = (x: number): string => x.toFixed(2)

/** Signed error with a real minus sign, e.g. "+4.89" or "−0.88". */
export function fmtSigned(x: number): string {
  const s = Math.abs(x).toFixed(2)
  if (Number(s) === 0) return '0.00'
  return (x < 0 ? '−' : '+') + s
}

export const fmtInt = (n: number): string => n.toLocaleString('en-US')

export const THIRD_NAME = ['own third', 'middle third'] as const
