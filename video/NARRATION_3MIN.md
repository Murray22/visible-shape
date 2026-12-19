# Narration script: VISIBLE_SHAPE three-minute video (provisional timing)

Generated from `src/timeline3.ts` by `npm run narration`; do not edit by hand. The on-screen captions show exactly
this text. It is the first draft from `candidates/visible_shape/SCRIPT_DRAFT.md`, timed at about 2.5 words per second;
once Steve has edited and recorded it, the captions and the cut are re-timed to the recording.

Total: 410 spoken words (numerals counted as read aloud) plus Steve's line, 29 lines, composition length 158.6 s.

| Time | Words | Words per second | Line |
|---|---|---|---|
| 00:00.4 to 00:03.6 | 8 | 2.5 | Broadcast tracking only sees what the camera sees. |
| 00:04.1 to 00:09.9 | 13 | 2.2 | In twenty A-League matches, the camera catches 63% of player-frames in play. |
| 00:10.1 to 00:15.8 | 14 | 2.5 | All ten outfield defenders are on screen in only 16% of defending frames. |
| 00:16.2 to 00:20.3 | 13 | 3.2 | So how wrong is a team's line height when defenders are off screen? |
| 00:20.4 to 00:22.3 | 5 | 2.6 | And can you fix it? |
| 00:22.6 to 00:27.0 | 12 | 2.7 | The camera follows the ball, so it usually drops the deepest defenders. |
| 00:27.2 to 00:32.9 | 19 | 3.3 | Measure the line from the visible players and it sits about 3.4 metres too high on average. |
| 00:33.1 to 00:37.8 | 14 | 3.0 | Even averaged over a team's matches, it's off by about the gap between teams, |
| 00:38.0 to 00:43.1 | 15 | 2.9 | and all thirteen teams come out too high, though their order mostly holds (checked afterwards). |
| 00:43.2 to 00:50.3 | 22 | 3.1 | I'm interested in what happens when the limitations of our tracking data become indistinguishable from the tactical behaviour we're trying to measure. |
| 00:51.0 to 00:54.1 | 8 | 2.6 | To test a fix, I needed the truth. |
| 00:54.2 to 00:58.7 | 12 | 2.7 | Just over a hundred thousand frames have all ten defenders on screen. |
| 00:58.8 to 01:03.9 | 17 | 3.3 | I hid players using real camera views from other matches, with the ball in the same spot. |
| 01:04.1 to 01:08.4 | 11 | 2.6 | I compared three ways to rebuild the line: visible players only; |
| 01:08.8 to 01:12.5 | 12 | 3.2 | a fill-in that puts each hidden defender at their role's usual spot; |
| 01:12.6 to 01:15.9 | 10 | 3.0 | and an estimator that also reads where visible defenders stand. |
| 01:16.1 to 01:19.5 | 9 | 2.6 | I wrote the plan down before running the analysis. |
| 01:19.6 to 01:22.9 | 7 | 2.1 | Visible-only missed by 6.6 metres. |
| 01:23.1 to 01:28.4 | 13 | 2.5 | The fill-in cut that to 3.5, removing almost all the bias. |
| 01:28.6 to 01:33.4 | 15 | 3.1 | The estimator got to 1.8, better than the fill-in in all twenty matches. |
| 01:34.0 to 01:36.3 | 9 | 3.9 | But the gain is all in the middle third. |
| 01:36.5 to 01:39.1 | 9 | 3.5 | In a team's own third I can't find one. |
| 01:39.4 to 01:46.0 | 21 | 3.2 | The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres. |
| 01:46.6 to 01:56.9 | 25 | 2.4 | The estimator cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two percent. |
| 01:57.6 to 02:03.4 | 15 | 2.6 | With the ball in your own or middle third, don't average a visible-only line height. |
| 02:03.6 to 02:12.4 | 28 | 3.2 | Place hidden players by role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator. |
| 02:12.8 to 02:19.8 | 22 | 3.1 | It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth to test against. |
| 02:20.1 to 02:31.6 | 27 | 2.3 | It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a Python package, runs the masking test on any shape metric. |
| 02:31.9 to 02:38.4 | 5 | 0.8 | Code and explorer: link below. |
