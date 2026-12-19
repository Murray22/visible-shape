#!/bin/bash
# Review images for a rendered video: contact sheets (2 fps), a 12-frame strip around every fast move,
# and a phone test (360 px wide frames, 1 fps). Usage: checks/review.sh <video.mp4> <out_dir>
set -euo pipefail
V=$1
OUT=$2
mkdir -p "$OUT"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")

# 2 fps contact sheets, 20 s each (40 tiles, 8 x 5)
for i in 0 1 2; do
  S=$((i * 20))
  ffmpeg -loglevel error -y -ss $S -t 20 -i "$V" -vf "fps=2,scale=240:-1,tile=8x5" -frames:v 1 "$OUT/contact_$((i + 1)).png"
done

# 12-frame strips around each fast move: name start end (seconds)
while read -r NAME T0 T1; do
  [ -z "$NAME" ] && continue
  L=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", b-a}')
  F=$(awk -v l="$L" 'BEGIN{printf "%.4f", 12/l}')
  ffmpeg -loglevel error -y -ss "$T0" -t "$L" -i "$V" -vf "fps=$F,scale=320:-1,tile=6x2" -frames:v 1 "$OUT/strip_$NAME.png"
done <<'MOVES'
hook_jump 0.3 1.7
rewind 2.9 3.7
camera_drop 9.4 10.2
visible_rise 11.4 12.7
fill_line 17.3 18.3
estimator_sweep 25.5 26.8
wipe_bars 28.9 29.6
bars_grow 29.5 31.0
wipe_teams 35.5 36.2
team_shift 36.8 38.1
wipe_limits 42.9 43.6
wipe_closing 50.5 51.2
cards_out_bars 35.1 35.7
MOVES

# phone test: 360 px wide, 1 fps, 30 tiles per sheet (5 x 6)
for i in 0 1; do
  S=$((i * 30))
  ffmpeg -loglevel error -y -ss $S -t 30 -i "$V" -vf "fps=1,scale=360:-1,tile=5x6" -frames:v 1 "$OUT/phone_$((i + 1)).png"
done
echo "review images in $OUT (video ${DUR}s)"
