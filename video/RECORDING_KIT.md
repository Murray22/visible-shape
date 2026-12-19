# Recording kit, 3-minute video (generated)

Generated from `src/timeline3.ts` by `npm run narration`; do not edit by hand (`npm run check` fails if it is stale).
Everything needed to record the narration and drop it into the 3-minute cut with one command. The script below is the
caption text (the captions are the narration, word for word; `NARRATION_3MIN.md` is the same text with its timing).
Numbers are from the corrected run (2026-11-18 orientation fix) and the frame match 1874553, frame 22430.

## Budget

- Limit: 3:00 (180.0 s). The render is refused above that (sensor 3, and `npm run retime` refuses before writing).
- Words are spoken words: numerals count as read aloud ("101,367" is nine words, "3.4" three, "63%" two). Until
  2026-12-11 the counter split on spaces and undercounted them (the 12-10 script was 405 spoken words, not 381).
- Script: 410 spoken words (392 written) plus your own line, counted as 20 words. With the 0.8 s lead-in
  and tail that is 164.8 s at 2.5 words a second and 179.1 s at 2.3 (margin 0.9 s at the slow read).
- `npm run check` fails if the script would pass 180 s at 2.3 words a second (sensor 3, "spoken length", with planted
  tests). About -18 spoken words can be added before it fails.
- Time one read-through with a stopwatch before recording. If it is over 175 s, use the cut list at the end.

## The script, by section

Seconds are speaking time at 2.5 and 2.3 words a second. "Slot" is where the provisional cut puts the section now; the
re-time replaces it with your recording.

### 1. What I did: 53 words, 21 s at 2.5 words/s, 23 s at 2.3 (slot 0.4 to 22.3 s)

| id | words | line |
|---|---|---|
| c1 | 8 | Broadcast tracking only sees what the camera sees. |
| c2 | 13 | In twenty A-League matches, the camera catches 63% of player-frames in play. |
| c3 | 14 | All ten outfield defenders are on screen in only 16% of defending frames. |
| c4 | 13 | So how wrong is a team's line height when defenders are off screen? |
| c5 | 5 | And can you fix it? |

### 2. Why it matters: 82 words, 33 s at 2.5 words/s, 36 s at 2.3 (slot 22.6 to 50.3 s)

| id | words | line |
|---|---|---|
| c6 | 12 | The camera follows the ball, so it usually drops the deepest defenders. |
| c7 | 19 | Measure the line from the visible players and it sits about 3.4 metres too high on average. |
| c9 | 14 | Even averaged over a team's matches, it's off by about the gap between teams, |
| c10 | 15 | and all thirteen teams come out too high, though their order mostly holds (checked afterwards). |
| c11 | 22 | I'm interested in what happens when the limitations of our tracking data become indistinguishable from the tactical behaviour we're trying to measure. |

### 3. How I tested it: 178 words, 71 s at 2.5 words/s, 77 s at 2.3 (slot 51.0 to 116.9 s)

| id | words | line |
|---|---|---|
| c12 | 8 | To test a fix, I needed the truth. |
| c13 | 12 | Just over a hundred thousand frames have all ten defenders on screen. |
| c14 | 17 | I hid players using real camera views from other matches, with the ball in the same spot. |
| c16 | 11 | I compared three ways to rebuild the line: visible players only; |
| c17 | 12 | a fill-in that puts each hidden defender at their role's usual spot; |
| c18 | 10 | and an estimator that also reads where visible defenders stand. |
| c19 | 9 | I wrote the plan down before running the analysis. |
| c20 | 7 | Visible-only missed by 6.6 metres. |
| c21 | 13 | The fill-in cut that to 3.5, removing almost all the bias. |
| c22 | 15 | The estimator got to 1.8, better than the fill-in in all twenty matches. |
| c23 | 9 | But the gain is all in the middle third. |
| c24 | 9 | In a team's own third I can't find one. |
| c25 | 21 | The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres. |
| c25b | 25 | The estimator cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two percent. |

### 4. What it means, and what's open: 97 words, 39 s at 2.5 words/s, 42 s at 2.3 (slot 117.6 to 158.4 s)

| id | words | line |
|---|---|---|
| c26 | 15 | With the ball in your own or middle third, don't average a visible-only line height. |
| c27 | 28 | Place hidden players by role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator. |
| c28 | 22 | It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth to test against. |
| c29 | 27 | It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a Python package, runs the masking test on any shape metric. |
| c30 | 5 | Code and explorer: link below. |

Post hoc labels: c10 says "(checked afterwards)" for c9 and c10; c25 says "The rest was checked afterwards" once, for
c25, c25b and c27. On screen the same lines carry a tag ("post hoc", "checked afterwards", "check added afterwards").
Numbers said in words are checked too: "a hundred thousand" for 101,367 and "three percent" for 3.1% are printed by
`npm run check` as the only rounded numbers besides "16%".

## Before you record: changing words

- Your line goes in `src/timeline3.ts` as the text of caption `c11` (replace the bracketed placeholder), and in
  `candidates/visible_shape/SCRIPT_DRAFT.md`. Then `npm run narration`.
- Any other wording change: edit the caption text in `src/timeline3.ts`, then `npm run narration`. Every number you
  say must be in `docs/CLAIMS.md`; `npm run check` fails on one that is not.
- To cut a line: delete its caption entry from `SEGMENTS3` in `src/timeline3.ts`, then `npm run narration`. The re-time
  works with whatever captions are left.

## Recording

- One continuous take is easiest (re-record a fluffed line by pausing and saying it again, then cut the bad one in
  Audacity before export). Mono WAV, 48 kHz, quiet room, about a hand's width from the mic.
- **Leave a clear pause (half a second is plenty) between captions.** The re-time finds caption starts from those
  pauses. Short pauses inside a caption are fine.
- Optional level clean-up: `ffmpeg -i raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -ac 1 narration.wav`

## After recording: one command

From `video/`:

```
npm run retime -- /path/to/narration.wav
```

It finds the start of each caption in the recording, re-times `src/timeline3.ts` to your voice (scenes stretch or
shrink with the speech; the one-minute composition's own timings and every length stay as they are), puts the audio
in the 3-minute cut, and prints old and new start per caption plus the new length and margin. It writes nothing and
exits 1 if the cut would pass 180.0 s or the caption starts come out of order.

Then:

```
npm run check     # layout, numbers and duration sensors, about 5 minutes
npm run final3    # renders out/final_3min.mp4 with your voice
```

If a caption lands at the wrong place (for example a pause in the middle of a line was taken as a caption start):
open the audio in Audacity, File > Import > Labels > `audio/labels_auto.txt` (the re-time writes it), drag the wrong
label to where that caption really starts, File > Export > Export Labels to `audio/labels.txt`, and run

```
git checkout src/timeline3.ts
npm run retime -- /path/to/narration.wav audio/labels.txt
```

(The `git checkout` restores the provisional timing first, since the re-time maps from the timing it finds in the file.
Commit your wording changes to `src/timeline3.ts` before the first re-time, or the checkout drops them too.) The re-time's own tests: `npm run test:retime` (including the two refusals).

## Cuts already made (2026-12-05)

To fit a 2.3 words/s read with a 20-word line of yours (26 words out, 407 to 381, counted by the old whitespace split):

- c4 "So I asked: if you measure how high a team's back line sits, how wrong is it when defenders are off screen?" ->
  "So I asked: how wrong is a team's line height when defenders are off screen?" (7 words)
- c8 "On a single frame it's off by 6.6 metres." deleted (9 words); c20 says it ("Visible-only missed by 6.6 metres").
- c14 "...the way a real camera would, using camera views from other matches..." -> "...using real camera views from
  other matches..." (5 words)
- c15 "About two defenders disappear per frame." deleted (6 words); the masks panel shows 2.1 on screen.
- c9 reworded to the quantity on the card it plays over (the 13-team-average error): "Averaged over a match, the shift is
  about the gap between two teams," -> "Averaged over each team's matches it's still off by about the spread between teams,"
  (+1 word)


## Changes on 2026-12-11 (old -> new)

- c2 (trim: the source is on screen): "In twenty A-League matches from SkillCorner, the camera catches 63% of player-frames in play." -> "In twenty A-League matches, the camera catches 63% of player-frames in play."
- c3 (trim): "All ten outfield defenders are on screen together in only 16% of defending frames." -> "All ten outfield defenders are on screen in only 16% of defending frames."
- c4 (trim): "So I asked: how wrong is a team's line height when defenders are off screen?" -> "So how wrong is a team's line height when defenders are off screen?"
- c6 (writing pass S1 ("usually", as the README), then trimmed): "The camera follows the ball. So the defenders it drops are the deepest ones." -> "The camera follows the ball, so it usually drops the deepest defenders."
- c7 (trim): "Measure the line from the players you can see and it sits too high, by about 3.4 metres on average." -> "Measure the line from the visible players and it sits about 3.4 metres too high on average."
- c9 (writing pass S2, then "about": 3.47 m lies between the between-team SD 3.03 m and the SD of true team means 3.72 m): "Averaged over each team's matches it's still off by about the spread between teams," -> "Even averaged over a team's matches, it's off by about the gap between teams,"
- c10 (writing pass S3 (5 of 13 teams move); spoken post hoc label kept): "and in a league table built that way all thirteen teams come out too high (both checked afterwards)." -> "and all thirteen teams come out too high, though their order mostly holds (checked afterwards)."
- c12 (trim): "To test a fix, I needed frames where I know the truth." -> "To test a fix, I needed the truth."
- c13 (writing pass S5: a number you can say (101,367 stays on screen)): "101,367 frames show all ten defenders." -> "Just over a hundred thousand frames have all ten defenders on screen."
- c14 (trim): "I hid players in those using real camera views from other matches with the ball in the same spot." -> "I hid players using real camera views from other matches, with the ball in the same spot."
- c16 (trim): "Then I compared three ways to get the line back: visible players only;" -> "I compared three ways to rebuild the line: visible players only;"
- c18 (trim): "and an estimator that also reads where the visible defenders stand." -> "and an estimator that also reads where visible defenders stand."
- c19 (trim: "each of the 20 matches is held out in turn" is on screen under the bars): "I wrote the plan down before running the analysis, and held out each match in turn." -> "I wrote the plan down before running the analysis."
- c21 (trim): "The fill-in cut that to 3.5 and took out almost all the bias." -> "The fill-in cut that to 3.5, removing almost all the bias."
- c25 (one spoken post hoc marker for c25, c25b and c27): "At the real mix of hidden players, the estimator's edge shrinks only a little, to about 1.6 metres (checked afterwards)." -> "The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres."
- c25b (new (CLAIMS "Big misses (error tails)", post hoc); writing pass S8; card "Off by more than 10 m"): (new line) -> "The estimator cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two percent."
- c26 (writing pass S6 (stock opener gone), shorter form): "So the advice is plain. If the ball is in your own or the middle third, don't average a visible-only line height." -> "With the ball in your own or middle third, don't average a visible-only line height."
- c27 (aside covered by c25; round-3 judges: names the estimator as the README does (team averages 0.55 fill-in, 0.31 estimator, CLAIMS team table)): "Fill the hidden defenders in at their role's usual spot, and the error in a team's average line drops from 3.5 metres to 0.5 (checked afterwards)." -> "Place hidden players by role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator."
- c28 (trim (round-3 time budget)): "It assumes you know each hidden player's role, and it says nothing about the attacking third, where there's no truth to test against." -> "It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth to test against."
- c29 (writing pass S7, package named as in pyproject.toml): "Everything is open: one command rebuilds the analysis, an explorer shows every held-out frame, and the masking trick can test any metric on broadcast tracking." -> "It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a Python package, runs the masking test on any shape metric."

## Cut list, if the read-through is still long

1. c30 "Code and explorer: link below." can go (5 words, 2 s); the closing card says "Link below".
2. c14 "..., with the ball in the same spot." -> "I hid players using real camera views from other matches." (7 words);
   the card on screen says "ball within 3 m of the same spot".

Do not cut c10's or c25's "checked afterwards", c25 and c25b (the real-mix result and the big misses), or c28 (the
limits): they are the disclosures.
