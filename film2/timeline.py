"""The film's single timeline: every time, position and level that picture and sound share. Times in seconds.

The story, in one continuous camera move (no cuts): a drop of light lifts off the screen and rises; the camera follows
it up through the ceiling, through the night rain into a storm cloud; the drop forms there, falls, and we fall with it
into a river; down the gorge, out to the sea at sunset; up with the warm air to the edge of space as the sun rises;
then the dive home, where the drop lands on the screen. Where the whole world changes, the camera is inside something
that fills the frame (dark, cloud, spray, haze), and the two scenes overlap there for a few frames (assemble.py
crossfades them), so the join cannot be seen.

Coordinates are from the seat: x to the right, y forward, z up (as in Spatial-Lab)."""
import math

FPS = 24
DUR = 112.0
FS = 48000

# Speaker directions from the seat (the measured layout used by Spatial-Lab and film I).
SPEAKERS = {
    "FL": (-0.437, 0.896, 0.085), "FR": (0.436, 0.894, 0.099),
    "TFL": (-0.345, 0.458, 0.819), "TFR": (0.374, 0.555, 0.743),
    "C": (0.0, 0.995, 0.103),
    "SL": (-0.812, -0.536, 0.230), "SR": (0.858, -0.472, 0.203),
}
VBAP_ORDER = ["FL", "FR", "TFL", "TFR", "C", "SL", "SR"]
FILE_ORDER = ["FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR"]       # 7.1 order; heights ride in BL/BR

# Rendered scenes: (start, end, engine for the animatic). Neighbours overlap where the frame is filled (hidden joins).
SCENES = {
    "echo": (8.0, 19.6, "eevee"),       # the room; the drop lifts off the screen; the camera tilts up into the ceiling dark
    "rise": (19.2, 30.4, "cycles"),     # up through the night rain into the cloud base           (join in the dark)
    "sky": (29.8, 47.0, "cycles"),      # inside the storm; the drop forms and falls; we fall with it into the river (join in cloud)
    "gorge": (46.6, 61.6, "cycles"),    # surfacing downstream, through the canyon                (join in the spray)
    "sea": (61.2, 79.6, "cycles"),      # out of the gorge's haze onto the sea at sunset; up into the cloud layer (join in haze)
    "space": (79.2, 87.0, "cycles"),    # above the clouds to the edge of space; sunrise; the dive  (join in cloud)
    "landing": (88.5, 102.0, "eevee"),
    "title": (102.0, 112.0, "eevee"),
}
# Stock: (name, Pexels id, film start, film end, in-point in the clip)
# (name, Pexels id, film start, film end, in-point in the clip[, white in nits / 100, cool grade, highlight boost in nits])
# The orbit clip is NASA footage (id 30623 is NASA SVS's page for the station's 4K camera), fetched from archive.org.
STOCK = []          # one continuous camera move cannot cut to footage (M1.3's clips: see stock.json and the plan doc)
# Candidate water clips and how their drops land (for tools/stock_events.py): (Pexels id, in-point, mode)
WATER_CANDIDATES = [(16392053, 4.0, "point"), (16478161, 0.2, "novel")]

# 0-8 s: black
TICK_L = 3.0
AIR = (4.0, 8.6)
# 8-18 s: echoes. Each ping comes from a speaker; the wave is drawn 100x slower than sound.
PINGS = [(8.6, "C"), (10.9, "FL"), (12.9, "FR"), (14.6, "TFL"), (16.2, "SR")]
GLINT = (17.0, 19.0)                            # the drop lifts off the screen and rises to the ceiling; the camera follows
TILT = (17.3, 19.4)                             # the camera tilts up after it, into the dark above the ceiling
PLINKS = [17.0, 46.0, 90.0]                     # the drop's plink: leaving the screen, landing on the river, coming home
WAVE_SPEED = 3.43                               # metres per second on screen
ROOM = dict(width=3.0, depth=3.4, height=2.7, seat=(0.0, 0.0, 1.05), front=2.4)   # front wall 2.4 m ahead
SPEAKER_DIST = 2.2                              # metres from the seat, for drawing the ping sources
# 19-30 s: rising through the night rain into the cloud base
RAIN = (19.0, 36.0)                             # rain falls past us as we rise, building to a downpour under the storm
CLOUD_BASE_AT = 29.6                            # the camera enters the cloud
WATER_EVENTS = "stock-events/water.json"        # impacts found in the water clip (tools/stock_events.py)
# 30-42 s: storm, rendered: where rain comes from. Strikes: (time, azimuth deg, elevation deg); thunder rolls towards
# the back after each. The 38.7 s strike is overhead. (The free stock lightning clips scouted were too dark to use.)
STRIKES = [(31.0, -30, 38), (33.4, 28, 52), (36.0, -58, 30), (38.7, 5, 80), (40.6, 42, 34)]
CUT_TO_BLACK = None                             # (no cut to black in the continuous version)
# 40.8-46 s: the drop falls out of the cloud and we fall with it
DROP_FALL = (40.8, 46.0)
OUT_OF_CLOUD = 42.2                             # below the cloud base: the river far below
DROP_HIT = 46.0                                 # the drop hits the river; the camera plunges after it
# 46.6-61.6 s: river gorge. Rock fins and an arch pass close: (time of closest approach, side) with side L, R or UP.
# (Same 15 s as M1.2, 3.4 s earlier, so its frames carry over.)
CANYON_ENTRY = 46.6
GORGE_SPEED = 24.0                              # metres per second down the river
GORGE_EXIT = (58.6, 61.6)                       # the walls fall away into bright haze over wide water
PASSES = [(t - 3.4, s) for t, s in [(51.6, "L"), (53.0, "R"), (54.3, "UP"), (55.6, "L"), (56.8, "R"), (57.9, "UP"),
                                     (58.9, "L"), (59.7, "R"), (60.4, "UP"), (61.0, "L")]]
PASS_SPEED = GORGE_SPEED                        # metres per second, relative to the camera
PASS_OFFSET = {"L": (-2.6, 0.0, 0.3), "R": (2.6, 0.0, 0.2), "UP": (0.0, 0.0, 2.6)}
OPEN = (61.5, 64.0)                             # (unused while FULL_FRAME) the frame grows from 2.39:1 to 16:9
SCOPE = 2.39
# 61.6-79.6 s: the sea at sunset, then rising with the warm air into the cloud layer
VALLEYS = (61.6, 79.2)                          # (name kept for the sound bus: the open-air bed)
SEA_SLOW = (64.0, 71.0)                         # from the gorge's 24 m/s down to a glide
CLIMB = (72.0, 79.4)                            # the camera tilts up and climbs; into the cloud layer at the end
# 79.6-87 s: the edge of space. The sun breaks over the Earth's edge at 82 s; at 85 s the camera turns down and dives
ORBIT = (79.6, 87.0)
SUN_CREST = 82.0
DIVE = (85.0, 87.0)
FADE_OUT = (86.4, 87.0)
SILENCE = (87.0, 90.0)                          # digital zero; from 88.5 s the drop is seen falling in silence
# 88.5-102 s: the landing. The drop hits the glass, four rings spread (a solo thump each), the fifth bursts.
HIT = 90.0
RINGS = [91.0, 91.75, 92.5, 93.25]             # solo thumps: nothing else sounds
BURST = 94.0
THUMPS = RINGS + [BURST + 0.75 * k for k in range(8)]
# 102-112 s: title
TITLE_IN = (103.0, 105.5)
LIGHT_OUT = 110.0
TICK_R = 111.0


def frame_of(t):
    return int(round(t * FPS))


def scene_frame(name, t):
    """Frame number inside a scene's render (1-based) for film time t, never past the scene's last frame
    (a scene whose length is not a whole number of frames, e.g. 11.6 s, would otherwise ask for one too many)."""
    a, b, _ = SCENES[name]
    return min(int(round((t - a) * FPS)) + 1, int(round((b - a) * FPS)))


def polar(az_deg, el_deg, r=1.0):
    az, el = math.radians(az_deg), math.radians(el_deg)
    return (r * math.sin(az) * math.cos(el), r * math.cos(az) * math.cos(el), r * math.sin(el))


def pass_pos(t, tp, side):
    """Position of a canyon pass relative to the camera at film time t."""
    ox, oy, oz = PASS_OFFSET[side]
    return (ox, oy - PASS_SPEED * (t - tp), oz)


FULL_FRAME = True                               # the author: use the whole 104" screen, no letterbox


def aspect(t):
    """Picture aspect ratio at time t (16:9 throughout while FULL_FRAME is set)."""
    if FULL_FRAME:
        return 16 / 9
    a, b = OPEN
    if t <= a:
        return SCOPE
    if t >= b:
        return 16 / 9
    x = (t - a) / (b - a)
    x = x * x * (3 - 2 * x)
    return 1 / ((1 - x) / SCOPE + x * 9 / 16)
