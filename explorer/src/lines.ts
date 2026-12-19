// The four line-height lines: one fixed colour and dash pattern each (the colours are also used in the video).
export type LineKey = 'truth' | 'V' | 'F' | 'E'

export const LINES: { key: LineKey; label: string; color: string; dash: string | undefined; note: string }[] = [
  { key: 'truth', label: 'True line', color: '#FFFFFF', dash: undefined, note: 'all ten defenders known' },
  { key: 'V', label: 'Visible-only', color: '#FF6B3D', dash: '2 1', note: 'only defenders inside the view' },
  { key: 'F', label: 'Fill-in', color: '#4DA3FF', dash: '0.5 0.9', note: 'hidden defenders put at a typical spot' },
  { key: 'E', label: 'Estimate', color: '#2EE6A6', dash: '3 0.8 0.6 0.8', note: 'fill-in plus a learned correction' },
]
