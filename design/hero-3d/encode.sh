#!/bin/sh
# Turns rendered frames into the web assets in apps/web/public/hero.
cd "$(dirname "$0")" || exit 1
O=../../apps/web/public/hero; mkdir -p "$O"
IN="-loglevel error -y -framerate 24 -i out/film/f%04d.png"
X="-c:v libx264 -profile:v high -preset slow -pix_fmt yuv420p -movflags +faststart -an"
G="noise=alls=2:allf=t"   # a trace of grain hides banding in the dark corridor
ffmpeg $IN -vf "$G" $X -crf 20 "$O/film-wide.mp4" &
# portrait: the crop follows the shot, from the centred door to Gembul on the right
ffmpeg $IN -vf "crop=506:900:x='(iw-506)*(0.5+0.26*pow(min(max((n-118)/46,0),1),2)*(3-2*min(max((n-118)/46,0),1)))':y=0,scale=720:-2:flags=lanczos,$G" $X -crf 21 "$O/film-portrait.mp4" &
magick out/film/f0000.png -quality 86 "$O/door-wide.webp"
magick out/film/f0000.png -crop 506x900+547+0 +repage -resize 720x "$O/door-portrait.webp"
magick out/still/seat0216.png -quality 86 "$O/seat-wide.webp"
magick out/still/seat0216.png -crop 810x1440+1330+0 +repage -quality 86 "$O/seat-portrait.webp"
magick out/film/f0052.png -quality 84 "$O/threshold.webp"
mkdir -p "$O/avatar"
for f in out/avatar/*.png; do magick "$f" -quality 82 "$O/avatar/$(basename "$f" .png).webp"; done
wait; ls -la "$O"
