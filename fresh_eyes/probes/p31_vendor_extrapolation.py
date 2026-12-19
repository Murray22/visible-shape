"""PROBE 31 (visible-shape feasibility, DESCRIPTIVE ONLY): how the vendor's own fill behaves for DEFENDERS, by ball zone.
All in-play defending frames with ball xy (10 outfield defenders on pitch; all ball cells including the opponent third).
Rows are defender rows: detected (is_detected=1), extrapolated (listed, is_detected=0) or unlisted (absent from the frame).
(1) shares by ball cell and by position group; (2) share of frames in which all 10 defenders are listed (a vendor shape is computable) and in which
that listing includes >= 1 extrapolated defender (a vendor-filled frame); (3) polygon fidelity for defenders: P(detected | inside the camera polygon),
P(detected | outside) and P(inside | extrapolated), by depth third -- this is how well the polygon proxy for a mask matches the vendor's own flags.
Nothing is masked and no shape is computed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
from p26_ballzones import cell, DEPTH, LAT
from p28_hidden_patterns import inpoly
if __name__ == '__main__':
    R = [load(m) for m in match_ids()]
    cat = lambda k: np.concatenate([r[k] for r in R])
    S = cat('S'); GR = cat('GR'); A = cat('A'); B = cat('B'); L = cat('L'); poly = cat('poly'); okb = np.isfinite(cat('ba')) & np.isfinite(cat('bb'))
    cl = np.concatenate([cell(r) for r in R]); fv = np.concatenate([fullview(r) for r in R])
    has = np.isfinite(poly).all(1)
    print('defending frames with ball xy: %d' % okb.sum())
    print('\n(1) DEFENDER ROWS by ball cell: cell | frames | detected | extrapolated (listed, not detected) | unlisted')
    tot = lambda m: (np.array([(S[m] == 1).sum(), (S[m] == 0).sum(), (S[m] == -1).sum()]) / (S[m] >= -1).sum())
    for c in range(9):
        m = okb & (cl == c); p = tot(m); print('%s/%s | %d | %.3f | %.3f | %.3f' % (DEPTH[c // 3], LAT[c % 3], m.sum(), *p))
    p = tot(okb); print('ALL | %d | %.3f | %.3f | %.3f' % (okb.sum(), *p))
    print('\n    by position group (all cells) / own+middle third only (ball a < 2L/3) / opponent third: detected | extrapolated | unlisted')
    for g in range(5):
        row = []
        for m in (okb, okb & (cl // 3 < 2), okb & (cl // 3 == 2)):
            mm = m[:, None] & (GR == g); row.append('%.3f %.3f %.3f' % tuple(np.array([(S[mm] == 1).sum(), (S[mm] == 0).sum(), (S[mm] == -1).sum()]) / mm.sum()))
        print('    %s: %s' % (GROUPS[g], ' || '.join(row)))
    print('\n(2) VENDOR-FILLED FRAMES: share of defending frames (by depth third) with all 10 defenders listed | listed with >=1 extrapolated | full-view | at least one unlisted')
    for dd in range(3):
        m = okb & (cl // 3 == dd); alllisted = (S[m] >= 0).all(1); anyext = (S[m] == 0).any(1)
        print('%s | %.3f | %.3f | %.3f | %.3f' % (DEPTH[dd], alllisted.mean(), (alllisted & anyext).mean(), fv[m].mean(), (~alllisted).mean()))
    print('    mean # extrapolated defenders per frame (listed, not detected): ' + ', '.join('%s %.2f' % (DEPTH[dd], (S[okb & (cl // 3 == dd)] == 0).sum(1).mean()) for dd in range(3)))
    print('\n(3) POLYGON FIDELITY for defender rows (frames with polygon + ball xy; listed rows only): depth third | P(detected | inside) | P(detected | outside) | P(inside | extrapolated) | P(inside | detected) | share of rows outside')
    for dd in range(3):
        m = okb & has & (cl // 3 == dd); idx = np.flatnonzero(m)
        px = (L[idx][:, None] / 2 - A[idx]); py = B[idx]; ins = inpoly(px, py, poly[idx]); Sx = S[idx]; lst = Sx >= 0
        det = (Sx == 1)
        print('%s | %.3f | %.3f | %.3f | %.3f | %.3f' % (DEPTH[dd], det[ins & lst].mean(), det[~ins & lst].mean(), ins[Sx == 0].mean(), ins[det].mean(), (~ins & lst).sum() / lst.sum()))
