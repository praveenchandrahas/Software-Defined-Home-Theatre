#!/usr/bin/env bash
# Make Dolby Digital Plus (E-AC-3) test files of the film, for a soundbar or player that takes nothing else.
#   film2/eac3/make_eac3.sh FILM.mkv [OUTDIR]
# Needs ffmpeg, python3 with numpy and soundfile, git, and the .NET 8 SDK.
# Writes:
#   NAME-5.1.ec3     plain 5.1 E-AC-3, heights folded into the fronts: proves the path works
#   NAME-5.1.2.ec3   that 5.1 core plus a dependent substream carrying the two front heights
#                    (channel-based, no object coding; Cavern's merger does the packing)
#   NAME-5.1.2.mkv   the film's picture with the 5.1.2 track, ready to play
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
film="${1:?usage: make_eac3.sh FILM.mkv [OUTDIR]}"
out="${2:-$(dirname "$film")}"
mkdir -p "$out"
name="$(basename "${film%.*}")"; name="${name%-hdr10}"; name="${name%-sdr}"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
say() { printf '\n[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

say "1/6 Cavern (E-AC-3 merger by Bence Sganetz, github.com/VoidXH/Cavern)"
if [ -n "${CAVERN_DIR:-}" ]; then
  echo "  using your copy at $CAVERN_DIR"
elif [ -d "$here/cavern/.git" ]; then
  CAVERN_DIR="$here/cavern"; echo "  using $CAVERN_DIR ($(git -C "$CAVERN_DIR" rev-parse --short HEAD))"
else
  CAVERN_DIR="$here/cavern"; echo "  cloning into $CAVERN_DIR"
  git clone --depth 50 https://github.com/VoidXH/Cavern "$CAVERN_DIR"
fi

say "2/6 building eac3tool (the first build takes a minute or two)"
dotnet build "$here/eac3tool.csproj" -c Release -nologo -v minimal -p:CavernDir="$CAVERN_DIR" -o "$here/bin" 2>&1 \
  | grep -E " error |eac3tool ->" || true
tool=(dotnet "$here/bin/eac3tool.dll")
[ -f "$here/bin/eac3tool.dll" ] || { echo "build failed: run the dotnet build line above without the grep to see why"; exit 1; }

say "3/6 taking the 8-channel mix out of $film"
ffmpeg -v error -stats -y -i "$film" -map 0:a:0 -c:a pcm_s24le "$work/mix.wav"
python3 "$here/split.py" "$work/mix.wav" "$work/core.wav" "$work/tops.wav"

say "4/6 encoding with ffmpeg's E-AC-3 encoder"
echo "  core: 5.1 at 640 kb/s"
ffmpeg -v error -stats -y -i "$work/core.wav" -af "channelmap=channel_layout=5.1(side)" -c:a eac3 -b:a 640k -f eac3 "$work/core.ec3"
echo "  tops: 4 channels at 384 kb/s (relabelled FL FR TFL TFR in the next step)"
ffmpeg -v error -stats -y -i "$work/tops.wav" -af "channelmap=channel_layout=quad" -c:a eac3 -b:a 384k -f eac3 "$work/tops.ec3"
cp "$work/core.ec3" "$out/$name-5.1.ec3"

say "5/6 merging into one 5.1.2 stream, then decoding it back to check every channel arrived"
"${tool[@]}" merge "$out/$name-5.1.2.ec3" FL,FR,FC,LFE,SL,SR,FL,FR,TFL,TFR "$work/core.ec3" "$work/tops.ec3"
"${tool[@]}" check "$out/$name-5.1.2.ec3"

say "6/6 putting the picture back with each track"
for v in 5.1 5.1.2; do
  echo "  $name-$v.mkv"
  ffmpeg -v error -stats -y -i "$film" -i "$out/$name-$v.ec3" -map 0:v:0 -map 1:a:0 -c copy \
    -metadata:s:a:0 title="E-AC-3 $v" "$out/$name-$v.mkv"
done
ffprobe -v error -show_entries stream=codec_name,channels,channel_layout -of compact "$out/$name-5.1.2.mkv" | sed 's/^/  /'
say "done: in $out"
