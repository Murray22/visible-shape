// The narration script and the on-screen captions: one list, shown as captions and recorded by the entrant.
// NARRATION.md is generated from this file (npm run narration); the numbers check compares them.
export interface Segment {
  id: string;
  start: number; // seconds
  end: number;
  text: string;
}

export const SEGMENTS: Segment[] = [
  {id: 'hook', start: 0.4, end: 3.0, text: 'Hide three defenders and the line jumps.'},
  {
    id: 'setup',
    start: 3.2,
    end: 9.6,
    text: "Line height: the four deepest defenders' average distance from their goal line. Here, 31.3 m.",
  },
  {
    id: 'visible',
    start: 9.8,
    end: 14.6,
    text: 'The camera misses the deepest defenders: 6.8 m too high.',
  },
  {
    id: 'fill',
    start: 14.8,
    end: 23.4,
    text: "Fill-in sends hidden defenders to their role's typical spot. Here that does most of the work: 1.5 m too high.",
  },
  {
    id: 'estimator',
    start: 23.6,
    end: 29.0,
    text: 'The estimator also reads where the visible defenders are. Here: within 1.1 m.',
  },
  {
    id: 'frames',
    start: 29.1,
    end: 37.4,
    text: "Simulated views: visible-only is off 6.6 m, the estimator 1.8. With real hidden counts its edge over the fill-in shrinks only a little.",
  },
  {
    id: 'teams',
    start: 37.5,
    end: 43.5,
    text: 'Visible-only team averages are off by 3.5 m, the fill-in by 0.5. A check added afterwards.',
  },
  {
    id: 'limits',
    start: 43.85,
    end: 49.95,
    text: 'The estimator helps in the middle third, not the own. I claim nothing about the opponent third.',
  },
  {
    id: 'takeaway',
    start: 50.3,
    end: 59.0,
    text: 'A role fill-in removes most of the error in team averages; the estimator helps single middle-third frames. Code and explorer: link below.',
  },
];

export const wordCount = (s: string) => s.trim().split(/\s+/).length;
