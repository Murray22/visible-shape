# Video script, draft in Steve's voice (2026-11-10; numbers and three lines updated 2026-12-05; final pass 2026-12-11)

Drafted from `FACT_SHEET.md` in the voice of Steve's published writing. Steve edits it into his own words before
recording. Updated 2026-12-05 to the corrected run (2026-11-18 orientation fix): the fill-in and estimator numbers, the
real-mix line (the edge now shrinks only a little, to about 1.6 m, still over the bar), and "ran it once" dropped (there
was one re-run after the fix). After the blind check (2026-12-05): "before running the analysis" (feasibility probes ran before the plan), "about 3.4
metres" and "6.6 metres" for the spoken bias and frame error, and the team line now quotes the team-average figure the
screen shows (3.5 to 0.5). Then cut from 407 to 381 spoken words so it fits at 2.3 words/s with a 20-word line of Steve's (c4 shortened, the
single-frame and "two defenders" lines dropped, c14 shortened, c9 now describes the 13-team-average error on screen).
On 2026-12-11: the word counter now counts numerals as spoken (the 12-05 script was 405 spoken words, not 381);
the writing-pass edits went in (c6 "usually", c9 "more than the usual gap", c10 "their order mostly holds", c13 "just
over a hundred thousand", c26 without the stock opener, c29 naming the package); a new line on the big misses (post
hoc); "checked afterwards" is said once for c9/c10 and once for everything from the real-mix line on, and shown on
screen; and trims to fit 178 s at 2.3 words/s (list in `video/RECORDING_KIT.md`). The captions in
`video/src/timeline3.ts` are the source; this file mirrors them. Word counts and timing per section:
`video/RECORDING_KIT.md`. **One line is Steve's to write: his reason for
caring, in part 2.**

---

## 1. What I did (about 21 s)

Broadcast tracking only sees what the camera sees.

In twenty A-League matches, the camera catches 63% of player-frames in play. All ten outfield defenders are on screen
in only 16% of defending frames.

So how wrong is a team's line height when defenders are off screen? And can you fix it?

## 2. Why it matters (about 25 s plus your line)

The camera follows the ball, so it usually drops the deepest defenders.

Measure the line from the visible players and it sits about 3.4 metres too high on average. Even averaged over a
team's matches, it's off by about the gap between teams, and all thirteen teams come out too high, though
their order mostly holds (checked afterwards).

I'm interested in what happens when the limitations of our tracking data become indistinguishable from the tactical behaviour we're trying to measure.

## 3. How I tested it (about 70 s)

To test a fix, I needed the truth.

Just over a hundred thousand frames have all ten defenders on screen. I hid players using real camera views from other
matches, with the ball in the same spot.

I compared three ways to rebuild the line: visible players only; a fill-in that puts each hidden defender at their
role's usual spot; and an estimator that also reads where visible defenders stand.

I wrote the plan down before running the analysis.

Visible-only missed by 6.6 metres. The fill-in cut that to 3.5, removing almost all the bias. The estimator got to 1.8,
better than the fill-in in all twenty matches.

But the gain is all in the middle third. In a team's own third I can't find one.

The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres. The estimator
cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two
percent.

## 4. What it means, and what's open (about 37 s)

With the ball in your own or middle third, don't average a visible-only line height. Place hidden players by
role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator.

It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth
to test against.

It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a
Python package, runs the masking test on any shape metric.

Code and explorer: link below.
