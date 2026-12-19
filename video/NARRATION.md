# Narration script: VISIBLE_SHAPE one-minute video

Generated from `src/narration.ts` by `npm run narration`; do not edit by hand. The on-screen captions show
exactly this text. Steve records the voice (competition rule: voiced by the entrant); the times are where each
line is on screen in the silent cut, so the recording should follow them. First person, plain, no hype.

Total: 143 words, 9 lines, composition length 59.0 s.

| Time (s) | Words | Words per second | Line |
|---|---|---|---|
| 00:00.4 to 00:03.0 | 7 | 2.7 | Hide three defenders and the line jumps. |
| 00:03.2 to 00:09.6 | 15 | 2.3 | Line height: the four deepest defenders' average distance from their goal line. Here, 31.3 m. |
| 00:09.8 to 00:14.6 | 10 | 2.1 | The camera misses the deepest defenders: 6.8 m too high. |
| 00:14.8 to 00:23.4 | 20 | 2.3 | Fill-in sends hidden defenders to their role's typical spot. Here that does most of the work: 1.5 m too high. |
| 00:23.6 to 00:29.0 | 13 | 2.4 | The estimator also reads where the visible defenders are. Here: within 1.1 m. |
| 00:29.1 to 00:37.4 | 23 | 2.8 | Simulated views: visible-only is off 6.6 m, the estimator 1.8. With real hidden counts its edge over the fill-in shrinks only a little. |
| 00:37.5 to 00:43.5 | 16 | 2.7 | Visible-only team averages are off by 3.5 m, the fill-in by 0.5. A check added afterwards. |
| 00:43.9 to 00:50.0 | 17 | 2.8 | The estimator helps in the middle third, not the own. I claim nothing about the opponent third. |
| 00:50.3 to 00:59.0 | 22 | 2.5 | A role fill-in removes most of the error in team averages; the estimator helps single middle-third frames. Code and explorer: link below. |

## Script, to read aloud

Hide three defenders and the line jumps.

Line height: the four deepest defenders' average distance from their goal line. Here, 31.3 m.

The camera misses the deepest defenders: 6.8 m too high.

Fill-in sends hidden defenders to their role's typical spot. Here that does most of the work: 1.5 m too high.

The estimator also reads where the visible defenders are. Here: within 1.1 m.

Simulated views: visible-only is off 6.6 m, the estimator 1.8. With real hidden counts its edge over the fill-in shrinks only a little.

Visible-only team averages are off by 3.5 m, the fill-in by 0.5. A check added afterwards.

The estimator helps in the middle third, not the own. I claim nothing about the opponent third.

A role fill-in removes most of the error in team averages; the estimator helps single middle-third frames. Code and explorer: link below.

## Numbers in the script

Every number is in `docs/CLAIMS.md` (checked by `npm run check`): 31.3, 6.8, 1.5 and 1.1 m are
the chosen frame's line height and errors (media rows); 6.6 / 3.5 / 1.8 m are Table 1 frame RMSE under simulated camera
views, shown beside the real-hidden-count values 5.7 / 3.4 / 1.9 m (5.70 / 3.42 / 1.86, post hoc); 3.5 and 0.5 m are the RMSE of
the 13 team averages (3.47 and 0.55 m, post hoc), the same quantity on screen and aloud. "A check added afterwards" is the
plain-words version of post hoc; an on-screen tag carries the term. All numbers are from the corrected run (2026-11-18 orientation
fix). The frame is the rule's pick under that run (1874553/22430): the fill-in does most of the work and the estimator gets a little closer. The takeaway is at the paper's strength: the
role fill-in removes most of the error in team averages; the estimator helps single middle-third frames. The closing card
points to the video description for the link; the URL is one constant in `src/config.ts` for the final render.
