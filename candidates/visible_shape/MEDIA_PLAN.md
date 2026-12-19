# Media plan: 1-minute video and shape explorer for the VISIBLE_SHAPE entry

Written 2026-10-09 after Steve approved (video built from the game-explorer's pitch components; a shape explorer in the repo;
video checks borrowed from the "frame = function of its number" motion-design method). Nothing here is published: hosting a
demo or uploading the video is Steve's call.

*Note 2026-12-05: the numbers below (team-table targets, storyboard values) are the original run's. Under the 2026-11-18
orientation fix the media targets are keyed by orientation in `scripts/visible_shape_media.py`, the step 2 rule picks a new
video frame (1874553/22430) and a new own-third frame (1886347/18130), and CLAIMS.md holds the current values. The rules
themselves are unchanged.*

## Rules every step follows
- Real numbers only. Every number on screen or in the explorer's text appears in `docs/CLAIMS.md`, or is a
  new number produced by a committed script on all the data AND added to CLAIMS.md with its status before it is used.
- Frames shown are chosen by a rule written here before anyone looks at them (below). No hand-picked "nice" frames.
- Post hoc numbers are labelled post hoc wherever they appear (on screen: a small "post hoc" tag).
- Data never committed: derived media data goes to gitignored paths and is rebuilt from the downloaded data by a script.
- Reuse disclosed: `Pitch.tsx` (and any other component) copied from GameVibe's game-explorer prototype is credited in the
  README as reused code; the shape-specific parts are new.

## Step 2: media data (`scripts/visible_shape_media.py`, output under `outputs/media/`, gitignored)
Uses `scripts/visible_shape.py`'s functions with the spec-literal mask tag (held-out match id), as the blind verifier did, so
team-level numbers can be checked against its skeptic check 2. Table 1 values shown anywhere are quoted from CLAIMS.md, not
recomputed. Frame-specific numbers (the chosen frame's four line heights) are new: add them to CLAIMS.md as descriptive.
- **Video frame (rule fixed now):** among held-out test pairs (frame, mask 0) in the middle third with ball |b| <= 11.3 and exactly
  3 hidden defenders, take the first in (match id, frame) order whose |V - truth| and |E - truth| are each within 25% of that
  stratum's median absolute error (computed over all such pairs). Export: the 10 true positions, roles, the donor camera
  polygon, visible flags, ball, and the four line heights (truth, V, F, E), plus the fill-in positions of the hidden players.
- **Own-third companion frame:** same rule in the own third (used only if the video shows the own-third caveat).
- **Team table:** per team, true mean line height and the V, F, E means over its masked test frames (the blind verifier's
  skeptic check 2 at team level; post hoc). Must reproduce `verify/visible_shape_blind_numbers.md` check 2 to 2 decimals
  (V 3.46, F 0.56, E 0.32 m RMSE over 13 teams), else STOP.
- Test: a test that the frame rule rejects a frame outside the stratum and that the team-table check fails on a perturbed value.

## Step 3: video (`video/`, Remotion; node_modules gitignored)
- 60 s maximum, 1920x1080, 30 fps. Storyboard, written as named states with their exact values (truth, visible-only,
  fill-in, estimate line heights from the step 2 export), something changing every 2 to 4 s:
  - 0-2 s hook: the donor camera view drops over a full-view frame and the line jumps up by the visible-only error.
  - 2-10 s: rewind to the true line; who is hidden and why (camera polygon).
  - 10-20 s: the visible-only line rises again with its error counting up; "deepest defenders go missing".
  - 20-30 s: hidden defenders slide to their fill-in spots, the line drops; then the estimate.
  - 30-45 s: three short beats: per-frame RMSE (6.6 / 3.6 / 2.0 m), the team shift (every team about 3 m high, order kept),
    the caveats (own third lower bound, no attacking-third claim).
  - 45-60 s: takeaway (fill hidden defenders, don't average visible-only), repo URL placeholder.
- Gate: a 960x540 animatic with captions first; pacing fixed there before any polish or full render.
- Voice: Steve records it (rule: voiced by the entrant). The narration script is written separately (about 140 words), timed to
  the storyboard, and renders a silent cut with captions for review. Final render after Steve's recording.
- `video/RULES.md` (the guide): palette (colour only where it means something: true line, visible-only line, fill-in, estimate),
  embedded fonts, no timers or unseeded randomness, every number sourced.
- Sensors that must read zero before a render is shown to Steve, each shipped with a test that proves it fires:
  1. Layout: for sampled frames (every 5th), text boxes overlapping other text, text outside the 1920x1080 frame, runtime errors.
  2. Numbers: every number in the composition's text and data maps to a CLAIMS.md row (a planted fake number must fail).
  3. Duration: composition length <= 60.0 s.
  Then a still-frame review by a different reviewer from the builder, on: a contact sheet (2 fps, tiled), a 12-frame strip around
  every fast move, and a phone test (frames scaled to 360 px wide). It lists the 3 worst problems with timestamps (text
  overlapping during transitions, unreadable labels at phone size, dead beats, anything sliding without easing); fix, re-render,
  repeat, at most 3 rounds. Sound: narration only, plus at most a few quiet synthesized cues.

## Step 4: shape explorer (`explorer/`, Vite + React; built data gitignored)
- Mode 1 first: ground truth. Pick a full-view test frame (by match and frame, or "next in stratum"), choose a mask, see true,
  visible-only, fill-in and estimator lines with their errors. Mode 2 (real frames, vendor fill shown faded, no accuracy claim)
  and mode 3 (team table) only after mode 1 is accepted.
- Builds its data with `scripts/visible_shape_media.py --explorer`. Out of the box: `npm install && npm run build` documented
  in the README in at most two lines; the Python analysis must not depend on Node.
- Checks: the explorer's numbers for the video frame equal step 2's export; a browser check that the four lines render at
  the exported heights (drawn-SVG coordinates, not screenshots).
