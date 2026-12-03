#!/bin/bash
# The 15-minute GPU test for film II, on a rented NVIDIA machine (Vast.ai). It sets up Blender, renders hard frames of
# every scene at 1920x1080, and projects what the whole film would cost on this machine. It prints the time and the
# money spent every 5 seconds and stops itself at the time limit or at the film's spending cap, whichever comes first.
#
# usage, in the instance's terminal (PRICE is the $/hr Vast.ai shows for the instance):
#   curl -fsSL https://raw.githubusercontent.com/praveenchandrahas/Software-Defined-Home-Theatre/main/film2/cloud/gpu-test.sh | bash -s -- --price PRICE
# options:
#   --price 0.35       US$ per hour for this instance (required)
#   --booted-min 3     minutes the instance ran before you started this (default 3)
#   --spent 0          US$ already spent on Vast.ai for this film (default 0)
#   --minutes 15       time limit for the whole test, setup included (default 15)
#   --ref main         the branch or commit of the repository to test (default main)
# Nothing is uploaded. At the end, paste the block it prints back to Claude, then DESTROY the instance.
set -uo pipefail

PRICE="" BOOTED=3 SPENT=0 MINUTES=15 REF=main
while [ $# -gt 0 ]; do
  case "$1" in
    --price) PRICE="$2"; shift 2 ;;
    --booted-min) BOOTED="$2"; shift 2 ;;
    --spent) SPENT="$2"; shift 2 ;;
    --minutes) MINUTES="$2"; shift 2 ;;
    --ref) REF="$2"; shift 2 ;;
    *) echo "unknown option: $1"; exit 2 ;;
  esac
done
if [ -z "$PRICE" ]; then
  echo "Give the instance's price: ... | bash -s -- --price 0.35   (US\$ per hour, as Vast.ai shows it)"
  exit 2
fi

T0=$(date +%s)
WORK=/root/film2-gputest
mkdir -p "$WORK"
STATUS="$WORK/status"
echo "starting" > "$STATUS"
SETUP_LIMIT=$(( 8 * 60 ))                         # setup should take 3-6 minutes; past 8 something is wrong

money() {  # US$ spent on this instance so far, booted time included
  awk -v p="$PRICE" -v b="$BOOTED" -v s="$(( $(date +%s) - T0 ))" 'BEGIN { printf "%.3f", p * (b / 60 + s / 3600) }'
}
elapsed() { local s=$(( $(date +%s) - T0 )); printf "%02d:%02d" $(( s / 60 )) $(( s % 60 )); }

heartbeat() {  # every 5 s during setup: time, money, the current step
  while [ -f "$STATUS" ]; do
    echo "  [$(elapsed) elapsed | this machine \$$(money) | setup: $(cat "$STATUS" 2>/dev/null)]"
    if [ $(( $(date +%s) - T0 )) -gt $SETUP_LIMIT ]; then
      echo "!!! Setup has taken over 8 minutes. Stopping. Destroy the instance and tell Claude what the last lines say."
      kill -TERM $$ 2>/dev/null
      exit 1
    fi
    sleep 5
  done
}

step() { echo "$1" > "$STATUS"; echo; echo "-- $1"; }

echo "================================================================"
echo " Film II GPU test   price \$$PRICE/hr  =  \$$(awk -v p="$PRICE" 'BEGIN{printf "%.4f", p/60}') per minute"
echo " time limit ${MINUTES} min (setup included); film spending so far \$$SPENT; cap \$6.50"
echo " started $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "================================================================"
heartbeat &
HB=$!
trap 'rm -f "$STATUS"; kill $HB 2>/dev/null' EXIT

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"
export DEBIAN_FRONTEND=noninteractive

step "checking the GPU"
if ! nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; then
  echo "!!! No NVIDIA GPU visible. Destroy the instance; pick one with an NVIDIA GPU."
  exit 1
fi

step "installing system packages (fonts, libraries Blender needs)"
$SUDO apt-get update -q >"$WORK/apt.log" 2>&1
$SUDO apt-get install -y -q --no-install-recommends git curl ca-certificates unzip fonts-inter libegl1 libgl1 \
  libxi6 libxkbcommon0 libxxf86vm1 libxfixes3 libxrender1 libsm6 >>"$WORK/apt.log" 2>&1 \
  || echo "   (some packages failed; see $WORK/apt.log; carrying on)"

step "checking the Inter font (for the title)"
FONTS=/usr/share/fonts/opentype/inter
if [ ! -f "$FONTS/Inter-ExtraLight.otf" ]; then
  echo "   not found from the package; fetching Inter 4.0 from its GitHub release"
  curl -fsSL -o "$WORK/inter.zip" https://github.com/rsms/inter/releases/download/v4.0/Inter-4.0.zip \
    && unzip -q -o "$WORK/inter.zip" -d "$WORK/inter" \
    && $SUDO mkdir -p "$FONTS" \
    && $SUDO cp "$WORK"/inter/extras/otf/Inter-*.otf "$FONTS"/ \
    || echo "   !!! could not install Inter; the title frame will use Blender's own font (the timing is still valid)"
fi
ls "$FONTS"/Inter-ExtraLight.otf 2>/dev/null && echo "   font ok"

step "installing uv (Python package manager)"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh >"$WORK/uv.log" 2>&1
export PATH="$HOME/.local/bin:$PATH"
uv --version || { echo "!!! uv did not install; see $WORK/uv.log"; exit 1; }

step "fetching the film's code ($REF)"
cd "$WORK" || exit 1
if [ ! -d sdht ]; then
  git clone -q https://github.com/praveenchandrahas/Software-Defined-Home-Theatre.git sdht || { echo "!!! git clone failed"; exit 1; }
fi
cd sdht || exit 1
git fetch -q origin "$REF" 2>/dev/null; git checkout -q "$REF" || { echo "!!! no such branch or commit: $REF"; exit 1; }
git log -1 --format='   commit %h  %s'
cd film2 || exit 1

step "making a Python 3.13 environment"
uv venv -q -p 3.13 .venv >"$WORK/venv.log" 2>&1 || { echo "!!! could not make a Python 3.13 environment; see $WORK/venv.log"; exit 1; }

# Blender is one 428 MB wheel. Fetch it with curl first, so the download is visible and a slow host is caught in
# about 30 s (it gives up below 3 MB/s, where the download alone would take over 2.5 minutes) instead of at the
# 8-minute setup limit. A test on 2026-12-02 lost 8 minutes on a host that was still downloading.
BPY_WHL=bpy-5.3.0-cp313-cp313-manylinux_2_28_x86_64.whl
BPY_URL=https://files.pythonhosted.org/packages/a1/15/b54ab677660ca4bf957de2787f6ea394d3e1f275bb3587accffefadb7fe8/$BPY_WHL
BPY_SHA=5850cd39369e4cd8c67ed067d39ec1e57426103ddc709436e13209b56665c6a0
step "downloading Blender 5.3 (428 MB)"
if [ ! -f "$WORK/$BPY_WHL" ]; then
  ( while [ -f "$STATUS" ]; do
      sz=$(stat -c %s "$WORK/$BPY_WHL.part" 2>/dev/null || echo 0)
      echo "downloading Blender 5.3: $(( sz / 1000000 )) of 428 MB" > "$STATUS"; sleep 5
    done ) &
  DL=$!
  if ! curl -fsSL --speed-limit 3000000 --speed-time 30 -o "$WORK/$BPY_WHL.part" "$BPY_URL"; then
    echo "!!! The Blender download failed or ran under 3 MB/s for 30 s: this host's internet is too slow."
    echo "!!! Destroy the instance and pick one whose 'Inet down' in Vast.ai is 500 Mbps or more."
    kill $DL 2>/dev/null; exit 1
  fi
  kill $DL 2>/dev/null; wait $DL 2>/dev/null
  mv "$WORK/$BPY_WHL.part" "$WORK/$BPY_WHL"
fi
echo "$BPY_SHA  $WORK/$BPY_WHL" | sha256sum -c --quiet || { echo "!!! the Blender download is corrupt"; rm -f "$WORK/$BPY_WHL"; exit 1; }
echo "   download ok, checksum ok"

step "installing Blender 5.3, numpy and OpenEXR"
uv pip install -q --python .venv/bin/python "$WORK/$BPY_WHL" numpy OpenEXR >>"$WORK/venv.log" 2>&1 \
  || { echo "!!! bpy did not install; see $WORK/venv.log"; exit 1; }
.venv/bin/python -c "import bpy; print('   Blender', bpy.app.version_string)"

SETUP=$(( $(date +%s) - T0 ))
rm -f "$STATUS"; kill $HB 2>/dev/null; wait $HB 2>/dev/null
echo
echo "-- setup took $(elapsed) (\$$(money) so far). Rendering now."
.venv/bin/python cloud/gpu_test.py --price "$PRICE" --booted-min "$BOOTED" --spent "$SPENT" --minutes "$MINUTES" \
  --setup-sec "$SETUP" --out "$WORK/frames"
code=$?
echo
echo "test finished at $(elapsed), about \$$(money) on this machine. Log: $WORK/frames/gputest-log.jsonl"
echo ">>> DESTROY THE INSTANCE NOW in the Vast.ai console (the trash-can icon). 'Stop' still bills for the disk."
exit $code
