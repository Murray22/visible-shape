# Video rules: VISIBLE_SHAPE one-minute video

The binding rules are in `candidates/visible_shape/MEDIA_PLAN.md` (real numbers only, frames chosen by a written rule,
post hoc numbers tagged, derived data never committed, reused code credited). This file is how the video applies them.

## Palette: colour only where it means something

Four colours, each one measured quantity, each used for nothing else. Everything else is neutral grey or white text.

| Colour | Hex | Means |
|---|---|---|
| White | `#FFFFFF` | the true line (ground truth, from all ten tracked defenders) |
| Vermillion | `#FF6B3D` | the visible-only line (detected defenders only) |
| Blue | `#4DA3FF` | the fill-in line (hidden defenders at their role's usual spot) |
| Green | `#2EE6A6` | the estimate (fill-in plus the ridge correction) |

Neutrals: background `#0E1115`, panel `#14181E`, text `#EEF1F4`, muted `#9AA5B1`, faint `#5B6672`, players `#C5CDD6`.
The pitch is a flat neutral surface (the copied `Pitch.tsx` takes its colours as props). Hidden defenders are dashed grey rings;
the camera view is a white outline with the outside dimmed. Every line is also named in the right-hand readout beside a swatch of its colour, and sits at its own height on the pitch,
so colour is never the only cue (not tested with a colour-blindness simulation).

## Fonts

IBM Plex Sans (400, 600) and IBM Plex Mono (600, URL only), bundled from the `@fontsource` npm packages and imported in
`src/fonts.ts`. Nothing loads from the network at render time. Licence: SIL Open Font License 1.1, which allows
redistribution; the font files stay in `node_modules` (installed from `package-lock.json`) and are not committed.
Numbers use Plex Sans with tabular figures.

## Determinism: the frame is a function of the frame number

- Every scene takes `t = frame / fps` and computes everything from it. No `setTimeout`, `setInterval`, `Date`, `requestAnimationFrame`
  or CSS animation inside `src/`; no `Math.random` or any unseeded randomness. All timed events are named constants in `src/timeline.ts`.
- Easing is explicit (`src/theme.ts`): ease-out for things that arrive, ease-in-out for things that move between two states,
  ease-in for things that leave. Nothing slides at constant speed, and no number counts up: a counter would show values that are
  in no claim, so lengths and brackets grow and the number appears when the movement ends.
- Data comes from `public/data/*.json`, copied from `outputs/media/` by `npm run data` and imported at bundle time. It is gitignored
  and never committed. The line heights are recomputed from the player positions at build time and must equal the export.

## Every number is sourced

- The chosen frame's values are the `outputs/media/video_frame.json` export (CLAIMS.md media rows): match 1874553 frame 22430, the
  rule's pick under the 2026-11-18 orientation fix. 31.3, 38.1, 32.8, 30.2 m, errors +6.8, +1.5, -1.1 m, shown to one decimal
  (display rounding of 31.3, 38.145, 32.8305, 30.2380 and the errors). Until 2026-12-05 the video used the original run's pick,
  1899585/11330 (23.2 m; +4.9, +4.6, -0.9 m).
- 6.6 / 3.5 / 1.8 m are Table 1 frame RMSE under simulated camera views (6.58 / 3.52 / 1.76), always labelled as such and shown
  beside the lighter real-mix bars 5.7 / 3.4 / 1.9 m (5.70 / 3.42 / 1.86, post hoc: "reweighted to real hidden counts (check added
  afterwards)"). 54.7%, 1.31 and 2.03 are descriptive claims; 2.3 m is the verified middle-third gain over the fill-in (-2.34 m) and
  "no gain" the own-third difference (-0.01 m). The team chart is the 13 team averages from the 13-team table, one quantity,
  labelled "Error of 13 team averages (RMSE)": 3.5 / 0.5 / 0.3 m (3.47 / 0.55 / 0.31, post hoc), the same on screen and aloud.
  There is no "about 3 m" claim any more.
- `npm run check` fails on any numeric token (digits or number words) in the rendered text, captions or narration that does not map to
  a number in the claim and value columns of CLAIMS.md. Spoken forms count: "zero point two" is checked as 0.2 and "a hundred
  thousand" as 100,000. The only allow-list entries are printed by the check: the season label "2024/25", and three
  roundings in the 3-minute narration: 16 for 16.1%, 3 for the fill-in's 3.1% big-miss share, and "a hundred thousand"
  for the 101,367 full-view frames (as `checks/numbers.mjs` prints them).
- Honesty about this frame: here the fill-in does most of the work (1.5 m too high against 6.8 m for visible-only) and the estimator
  gets a little closer (1.1 m too low). The frame is the rule's pick (MEDIA_PLAN.md step 2) and is not swapped.

## Banned

- A centred title on a gradient.
- Everything fading in: things enter by slides, wipes, draws and pops. Whole cards may fade out; text is never clipped.
- Corner labels (logos, titles or stamps pinned to a screen corner). The source line sits in the right-hand column below the caption.
- Glow, blur and drop shadows.
- Text smaller than 26 px at 1080p; captions are 44 px, readout labels 40 px or more.

## Transitions never show part of a number

- Right-hand cards enter by sliding 40 px and leave as a whole card (a 0.2 s fade of the entire card). They are never clipped.
- Left-panel wipes reveal graphics only. Panel text is cleared (0.2 s) before a wipe and returns after it (`--ta` CSS variable
  on the panel, class `pt` on every text element), so no glyph is ever half revealed.
- The repository URL is one constant, `src/config.ts` `REPO_URL`. While it is empty the closing card says "Link below" (the video
  description carries the link). Nothing like "[repository URL]" is ever drawn.

## Sensors (`npm run check`, all must read zero before anything is shown)

1. `checks/layout.mjs`: in Remotion's own headless Chromium driven by playwright-core, the line boxes of every visible text node,
   at every 5th frame and at EVERY frame inside each transition window (`TRANSITION_WINDOWS` in `src/timeline.ts`: the four wipes
   and every card entering or leaving): text-on-text overlaps, text outside 1920x1080, text partly clipped by an ancestor's
   overflow or clip-path, runtime errors. Text hidden under an opaque element is not counted.
2. `checks/numbers.mjs`: described above.
3. `checks/duration.mjs`: every composition is 60.0 s or shorter (this one is 59.0 s); Main3 is 180.0 s or shorter, and its
   script, read at 2.3 words a second, fits 180 s. Words are spoken words: numerals are written out as read before counting
   ("101,367" is nine words, "3.4" three, "63%" two; British "and"; "m" after a number is "metres").

Each ships with a planted defect that must make it fail (`checks/fixtures/`, run as part of `npm run check`): an overlapping label,
a label past the frame edge, a card clipped mid-wipe, a label cut by overflow, a clip lasting one frame (missed at every 5th
frame, caught by the per-frame window), a thrown error, a fake number and a number word, a fake spoken decimal, a stale `NARRATION.md`, a 61 s composition, and
for the spoken length: the numeral word counts above, a numeral-heavy script that a whitespace count passes, and the
2026-12-10 script (`checks/fixtures/script_3min_2026-12-10.json`: 175.1 s by the old count, 185.6 s spoken).

## Commands

```
npm install
npm run data        # copy outputs/media/*.json into public/data/
npm run check       # the three sensors and their planted-defect tests
npm run animatic    # 960x540 silent, captions on -> out/animatic.mp4
npm run silent      # 1920x1080 silent cut -> out/silent_cut.mp4
npm run narration   # regenerate NARRATION.md, NARRATION_3MIN.md and RECORDING_KIT.md from the captions
checks/review.sh out/animatic.mp4 out/review_animatic   # contact sheets, move strips, phone test
```

No audio is rendered. The voiced render waits for Steve's recording (competition rule: voiced by the entrant).

## The 3-minute cut (Main3, added 2026-11-10)

The rules changed to a voiced video of up to 3 minutes covering what, why, how, and implications plus open-source potential.
`Main3` (`src/Video3.tsx`, `src/timeline3.ts`) replays the one-minute scenes through a time map (plays, holds and cuts) and
adds four panels (`src/scenes/NewScenes.tsx`): what the camera catches (63.0%, 16.1%), the frame's five camera views from
the explorer export (`checks/make-masks.mjs`, gated on mask 0 equalling `video_frame.json`), the big misses (share off by
more than 10 m: 14.6% / 3.1% / 0.2%, post hoc, tagged "checked afterwards"; added 2026-12-11), and the explorer. `Main` is
unchanged (pixel-identical stills before and after the refactor). The same three sensors run on both; Main3's limit is
180 s. Captions are the draft script (`NARRATION_3MIN.md`), timed at about 2.5 spoken words per second, until Steve records.
