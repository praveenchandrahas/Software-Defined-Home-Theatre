#!/usr/bin/env bash
# Make Dolby Digital Plus (E-AC-3) test files, for a soundbar or player that takes nothing else.
#   film2/eac3/make_eac3.sh SOURCE.mkv [OUTDIR] [ORDER]
# SOURCE is any file whose first audio track is the multichannel mix; ORDER names its channels
# (default: the film's 8-channel mix, FL,FR,FC,LFE,TFL,TFR,SL,SR; the 5.1.4 channel test is
# FL,FR,FC,LFE,SL,SR,TFL,TFR,TSL,TSR). Heights it can carry: TFL/TFR (front) and TSL/TSR (rear/top side).
# Needs ffmpeg, python3 with numpy and soundfile, git, and the .NET 8 SDK.
# Writes, named after SOURCE:
#   NAME-core5.1.mkv     the 5.1 core alone, heights folded in: proves the path works, and is the A/B reference
#   NAME-eac3.ec3        the core plus one extra stream per height pair (channel-based, no object coding)
#   NAME-eac3.mkv        the picture with that track, ready to play
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="${1:?usage: make_eac3.sh SOURCE.mkv [OUTDIR] [ORDER]}"
out="${2:-$(dirname "$src")}"
order="${3:-FL,FR,FC,LFE,TFL,TFR,SL,SR}"
mkdir -p "$out"
name="$(basename "${src%.*}")"; name="${name%-hdr10}"; name="${name%-sdr}"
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

say "3/6 taking the mix out of $src (order $order)"
ffmpeg -v error -stats -y -i "$src" -map 0:a:0 -c:a pcm_s24le "$work/mix.wav"
python3 "$here/split.py" "$work/mix.wav" "$work" --order "$order"
layout="$(cat "$work/layout.txt")"

say "4/6 encoding with ffmpeg's E-AC-3 encoder"
echo "  core: 5.1 at 640 kb/s"
ffmpeg -v error -stats -y -i "$work/core.wav" -af "channelmap=channel_layout=5.1(side)" -c:a eac3 -b:a 640k -f eac3 "$work/core.ec3"
streams=("$work/core.ec3")
for x in "$work"/extra*.wav; do
  [ -e "$x" ] || continue
  e="${x%.wav}.ec3"
  echo "  $(basename "$x" .wav): 4 channels at 384 kb/s (relabelled in the next step)"
  ffmpeg -v error -stats -y -i "$x" -af "channelmap=channel_layout=quad" -c:a eac3 -b:a 384k -f eac3 "$e"
  streams+=("$e")
done

say "5/6 merging ${#streams[@]} streams into one ($layout), then decoding it back to check every channel arrived"
"${tool[@]}" merge "$out/$name-eac3.ec3" "$layout" "${streams[@]}"
"${tool[@]}" check "$out/$name-eac3.ec3"

say "6/6 putting the picture back"
echo "  $name-core5.1.mkv (the core alone)"
ffmpeg -v error -stats -y -i "$src" -i "$work/core.ec3" -map 0:v:0 -map 1:a:0 -c copy \
  -metadata:s:a:0 title="E-AC-3 5.1 core only" "$out/$name-core5.1.mkv"
echo "  $name-eac3.mkv (core plus heights)"
ffmpeg -v error -stats -y -i "$src" -i "$out/$name-eac3.ec3" -map 0:v:0 -map 1:a:0 -c copy \
  -metadata:s:a:0 title="E-AC-3 channel-based, $(echo "$layout" | tr ',' ' ')" "$out/$name-eac3.mkv"
ffprobe -v error -show_entries stream=codec_name,channels,channel_layout -of compact "$out/$name-eac3.mkv" | sed 's/^/  /'
say "done: in $out"
