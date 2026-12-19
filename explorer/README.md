# Shape explorer (ground-truth mode)

An interactive companion to the VISIBLE_SHAPE entry. For any held-out full-view frame and any of its five simulated camera views it
shows the true defensive line height next to the visible-only, fill-in and estimator lines, with their errors in metres. Every
defender is known in these frames, so the error of each line is exact. Hidden defenders are drawn as outlines at their true spot,
with a thin line to the spot the fill-in uses; the shaded area is the camera view. The explorer opens on the video's frame
(match 1874553, frame 22430, view 1; the frame rule's pick under the 2026-11-18 orientation fix). Browsing is by match, a frame slider, the camera view (1 to 5), and Previous / Next within
a chosen stratum (ball in own or middle third, number of hidden defenders). The address bar holds the current frame, so a view can be
linked.

The browser only displays. Every number, including the fill-in spots and the estimate, is computed in Python by
`scripts/visible_shape_media.py` (the same leave-one-match-out run as the paper) and written to `explorer/public/data/`
(gitignored, about 10 MB, all 9,560 frames x 5 views, nothing thinned).

## Build

```
python scripts/visible_shape_media.py --explorer      # about 2 minutes once the data and caches exist (on a clean clone it first builds the video-frame file its gate needs); STOPs if a gate fails
npm install && npm run dev                             # or: npm run build, then npm run preview
```

The Python step does not need Node, and the app needs no Python once the data exist. A judge only needs Node 18 or later
and a browser. Run the Python step from the repository root with the repository's virtual environment (see the main README).

Gates inside the export: the video frame equals `outputs/media/video_frame.json` (line heights exactly, coordinates after rounding to
0.1 m), and the pooled RMSE of visible-only / fill-in / estimate over all exported views equals 6.583 / 3.501 / 1.743 m to three decimals (the blind rebuild under the
orientation fix; 6.604 / 3.610 / 1.942 before it).

These pooled values use the spec-literal mask seed (the held-out match id). The paper's Table 1 (and the pre-registered result) read 3.52 / 1.76 m for fill-in / estimate, from the run's draws seeded with the match index; the 0.02 m difference is mask-draw noise, and the page says so.

## Checks

```
npm test                  # unit tests: data loading, frame stepping within a stratum, address handling, and the built data
npm run check             # browser check (needs Playwright's Chromium), then a planted-failure self-test
npm run shots             # the two review screenshots into out/ (gitignored)
```

The browser check opens the video frame and three other frames chosen by a fixed rule, reads the drawn SVG geometry from the page
(never a screenshot), and asserts that each of the four lines, every defender, every fill-in spot and the ball sit at the exported
position within 0.05 m in pitch coordinates, that the printed values match, and that the console shows no errors. It also steps
through the controls. The self-test serves one match with the visible-only height 0.3 m too high and requires the check to fail.
Python gate tests are in `tests/test_visible_shape_media.py`.

## Reused code

`src/Pitch.tsx` is adapted from GameVibe's game-explorer prototype (`Pitch.tsx`), which is the author's own code, reused here under
this repository's MIT licence. Changes: markings drawn rotated (own goal at the bottom), neutral colours, Tailwind classes replaced by
CSS. The rest of the app is new. The four line colours are the video's.

Tracking and event data: SkillCorner Open Data.
