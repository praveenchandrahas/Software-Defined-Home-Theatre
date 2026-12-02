#!/bin/bash
# The final render of film II on a rented NVIDIA machine (Vast.ai). Checks the GPU first (seconds, not minutes, on a
# bad host), sets up Blender, then starts render_film.py under nohup so it survives the SSH session ending.
# Frames land in /root/film2-render/frames/<scene>/; a scene is ready to pull when its DONE file exists.
#
# usage, on the instance (Claude runs this over SSH):
#   curl -fsSL https://raw.githubusercontent.com/praveenchandrahas/Software-Defined-Home-Theatre/REF/film2/cloud/render-film.sh \
#     | bash -s -- --price 0.35 --spent 0.29 [--samples 192] [--ref main] [--booted-min 3] \
#       [--drive film2drive:SDHT/film2-render]
# --drive: back up to Google Drive while rendering, then stop this instance at the end (no one needs to stay connected).
# It needs an rclone remote of that name in /root/.config/rclone/rclone.conf (copied over before this runs).
# then: tail -f /root/film2-render/render.log      (or: cat /root/film2-render/frames/status.json)
set -uo pipefail

PRICE="" SPENT=0 SAMPLES=192 REF=main BOOTED=3 DRIVE="" EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    --price) PRICE="$2"; shift 2 ;;
    --spent) SPENT="$2"; shift 2 ;;
    --samples) SAMPLES="$2"; shift 2 ;;
    --ref) REF="$2"; shift 2 ;;
    --booted-min) BOOTED="$2"; shift 2 ;;
    --scenes) EXTRA+=(--scenes "$2"); shift 2 ;;
    --drive) DRIVE="$2"; EXTRA+=(--drive "$2"); shift 2 ;;
    --no-stop) EXTRA+=(--no-stop); shift ;;
    --cap) EXTRA+=(--cap "$2"); shift 2 ;;     # stop spending at this many US$ (default 6.50, in render_film.py)
    *) echo "unknown option: $1"; exit 2 ;;
  esac
done
[ -z "$PRICE" ] && { echo "Give the instance's price: --price 0.35 (US\$ per hour)"; exit 2; }

T0=$(date +%s)
WORK=/root/film2-render
mkdir -p "$WORK"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
export DEBIAN_FRONTEND=noninteractive
step() { echo; echo "-- [$(( $(date +%s) - T0 ))s] $1"; }

if pgrep -f render_film.py >/dev/null; then
  echo "render_film.py is already running here; not starting a second one. Log: $WORK/render.log"; exit 0
fi

step "checking the GPU: can a program actually use it? (a bad host fails here, in seconds)"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader || { echo "!!! no NVIDIA GPU visible"; exit 1; }
cat > "$WORK/cudacheck.py" <<'EOF'
import ctypes, sys
try:
    cu = ctypes.CDLL("libcuda.so.1")
except OSError as e:
    sys.exit("!!! libcuda.so.1 not loadable: %s" % e)
def ok(r, what):
    if r != 0:
        sys.exit("!!! CUDA %s failed (error %d): this host's GPU is not usable. Destroy it and pick another." % (what, r))
ok(cu.cuInit(0), "init")
dev = ctypes.c_int(); ok(cu.cuDeviceGet(ctypes.byref(dev), 0), "device")
ctx = ctypes.c_void_p(); ok(cu.cuDevicePrimaryCtxRetain(ctypes.byref(ctx), dev), "context")   # what failed on 2026-12-02
ok(cu.cuCtxSetCurrent(ctx), "make context current")
mem = ctypes.c_void_p(); ok(cu.cuMemAlloc_v2(ctypes.byref(mem), ctypes.c_size_t(1 << 30)), "1 GB allocation")
cu.cuMemFree_v2(mem); cu.cuDevicePrimaryCtxRelease(dev)
print("   GPU ok: context and a 1 GB allocation work")
EOF
if command -v python3 >/dev/null; then
  python3 "$WORK/cudacheck.py" || exit 1
else
  echo "   (no system python3; the GPU will be checked when Blender first renders)"
fi

step "checking the disk (the film's frames need about 10 GB)"
FREE=$(df -BG --output=avail /root | tail -1 | tr -dc 0-9)
echo "   ${FREE} GB free"
[ "$FREE" -lt 20 ] && { echo "!!! under 20 GB free: frames, Blender and logs will not fit. Pick an instance with 40 GB disk."; exit 1; }

step "installing system packages"
$SUDO apt-get update -q >"$WORK/apt.log" 2>&1
$SUDO apt-get install -y -q --no-install-recommends git curl ca-certificates unzip fonts-inter libegl1 libgl1 \
  libxi6 libxkbcommon0 libxxf86vm1 libxfixes3 libxrender1 libsm6 >>"$WORK/apt.log" 2>&1 \
  || echo "   (some packages failed; see $WORK/apt.log; carrying on)"
FONTS=/usr/share/fonts/opentype/inter
if [ ! -f "$FONTS/Inter-ExtraLight.otf" ]; then
  curl -fsSL -o "$WORK/inter.zip" https://github.com/rsms/inter/releases/download/v4.0/Inter-4.0.zip \
    && unzip -q -o "$WORK/inter.zip" -d "$WORK/inter" && $SUDO mkdir -p "$FONTS" \
    && $SUDO cp "$WORK"/inter/extras/otf/Inter-*.otf "$FONTS"/ \
    || { echo "!!! could not install the Inter font: the title would render in the wrong font. Stopping."; exit 1; }
fi
echo "   Inter font ok"

if [ -n "$DRIVE" ]; then
  step "Google Drive backup: rclone, and a test write to $DRIVE"
  command -v rclone >/dev/null || curl -fsSL https://rclone.org/install.sh | $SUDO bash >"$WORK/rclone.log" 2>&1
  rclone version | head -1 || { echo "!!! rclone did not install; see $WORK/rclone.log"; exit 1; }
  rclone mkdir "$DRIVE" && echo "write test $(date -u)" | rclone rcat "$DRIVE/.write-test" \
    && rclone deletefile "$DRIVE/.write-test" \
    || { echo "!!! cannot write to $DRIVE: is the rclone remote in /root/.config/rclone/rclone.conf?"; exit 1; }
  echo "   Drive ok: wrote and deleted a test file"
  if tr '\0' '\n' < /proc/1/environ 2>/dev/null | grep -q '^CONTAINER_API_KEY=' || [ -n "${CONTAINER_API_KEY:-}" ]; then
    echo "   this instance can stop itself at the end (CONTAINER_API_KEY present)"
  else
    echo "   !!! no CONTAINER_API_KEY: the instance will NOT stop itself; stop it in the Vast.ai console when done"
  fi
fi

step "installing uv"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh >"$WORK/uv.log" 2>&1
export PATH="$HOME/.local/bin:$PATH"
uv --version || { echo "!!! uv did not install"; exit 1; }

step "fetching the film's code ($REF)"
cd "$WORK" || exit 1
[ -d sdht ] || git clone -q https://github.com/praveenchandrahas/Software-Defined-Home-Theatre.git sdht || { echo "!!! clone failed"; exit 1; }
cd sdht && git fetch -q origin "$REF" && git checkout -q FETCH_HEAD || { echo "!!! no such branch or commit: $REF"; exit 1; }
git log -1 --format='   commit %h  %s'
cd film2 || exit 1

step "Python 3.13 and Blender 5.3 (428 MB; gives up under 3 MB/s)"
[ -d .venv ] || uv venv -q -p 3.13 .venv >"$WORK/venv.log" 2>&1 || { echo "!!! venv failed"; exit 1; }
BPY_WHL=bpy-5.3.0-cp313-cp313-manylinux_2_28_x86_64.whl
BPY_URL=https://files.pythonhosted.org/packages/a1/15/b54ab677660ca4bf957de2787f6ea394d3e1f275bb3587accffefadb7fe8/$BPY_WHL
BPY_SHA=5850cd39369e4cd8c67ed067d39ec1e57426103ddc709436e13209b56665c6a0
if ! .venv/bin/python -c "import bpy" 2>/dev/null; then
  if [ ! -f "$WORK/$BPY_WHL" ]; then
    curl -fL --progress-bar --speed-limit 3000000 --speed-time 30 -o "$WORK/$BPY_WHL.part" "$BPY_URL" \
      || { echo "!!! Blender download failed or under 3 MB/s: destroy and pick a host with faster internet"; exit 1; }
    mv "$WORK/$BPY_WHL.part" "$WORK/$BPY_WHL"
  fi
  echo "$BPY_SHA  $WORK/$BPY_WHL" | sha256sum -c --quiet || { echo "!!! Blender download corrupt"; rm -f "$WORK/$BPY_WHL"; exit 1; }
  uv pip install -q --python .venv/bin/python "$WORK/$BPY_WHL" numpy OpenEXR >>"$WORK/venv.log" 2>&1 \
    || { echo "!!! bpy did not install; see $WORK/venv.log"; exit 1; }
fi
.venv/bin/python -c "import bpy; print('   Blender', bpy.app.version_string)"

SETUP=$(( $(date +%s) - T0 ))
step "setup done in ${SETUP}s; starting the render in the background"
nohup .venv/bin/python cloud/render_film.py --price "$PRICE" --spent "$SPENT" --booted-min "$BOOTED" \
  --setup-sec "$SETUP" --samples "$SAMPLES" --out "$WORK/frames" "${EXTRA[@]}" >>"$WORK/render.log" 2>&1 &
sleep 3
pgrep -f render_film.py >/dev/null || { echo "!!! the render did not start:"; tail -20 "$WORK/render.log"; exit 1; }
echo "   running (pid $(pgrep -f render_film.py | head -1)). Log: $WORK/render.log  Status: $WORK/frames/status.json"
