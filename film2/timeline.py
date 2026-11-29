"""The film's single timeline: every time, position and level that picture and sound share. Times in seconds.

The story: one drop of water leaves the room, goes round the water cycle (rain, storm, a river gorge, valleys,
the planet seen from orbit) and comes back to land on the screen. A plink marks the drop each time we find it again.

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

# Rendered scenes: (start, end, engine for the animatic)
SCENES = {
    "echo": (8.0, 18.0, "eevee"),
    "storm": (30.0, 42.0, "eevee"),
    "drop": (42.0, 50.0, "eevee"),
    "gorge": (50.0, 65.0, "cycles"),
    "landing": (88.5, 102.0, "eevee"),
    "title": (102.0, 112.0, "eevee"),
}
# Stock: (name, Pexels id, film start, film end, in-point in the clip)
# (name, Pexels id, film start, film end, in-point in the clip[, white in nits / 100, cool grade, highlight boost in nits])
# The orbit clip is NASA footage (id 30623 is NASA SVS's page for the station's 4K camera), fetched from archive.org.
STOCK = [("water", 16478161, 18.0, 30.0, 0.2),            # rain on water, close up
         ("meadow", 15204084, 65.0, 69.0, 4.5, 0.9, False),     # out of the gorge: low and fast over green grass
         ("mist", 28701877, 69.0, 73.0, 0.8, 0.9, False),       # green mountains in cloud
         ("peaks", 10976054, 73.0, 79.0, 10.0, 0.9, False),     # snow on the peaks, where rivers start; then up to orbit
         ("orbit", 30623, 79.0, 86.2, 8.0, 0.9, False, 450.0)]  # NASA, ISS 4K reel 1 (public domain): a real sunrise over the limb
# Candidate water clips and how their drops land (for tools/stock_events.py): (Pexels id, in-point, mode)
WATER_CANDIDATES = [(16392053, 4.0, "point"), (16478161, 0.2, "novel")]

# 0-8 s: black
TICK_L = 3.0
AIR = (4.0, 8.6)
# 8-18 s: echoes. Each ping comes from a speaker; the wave is drawn 100x slower than sound.
PINGS = [(8.6, "C"), (10.9, "FL"), (12.9, "FR"), (14.6, "TFL"), (16.2, "SR")]
GLINT = (16.9, 17.7)                            # one glint falls from the top left of the dark room...
PLINKS = [17.7, 46.0, 90.0]                     # ...and the drop's plink: leaving the room, landing on the river, coming home
WAVE_SPEED = 3.43                               # metres per second on screen
ROOM = dict(width=3.0, depth=3.4, height=2.7, seat=(0.0, 0.0, 1.05), front=2.4)   # front wall 2.4 m ahead
SPEAKER_DIST = 2.2                              # metres from the seat, for drawing the ping sources
# 18-30 s: rain (stock water), building to a downpour
RAIN = (23.0, 36.0)                             # overhead rain builds after the close-up drops
WATER_EVENTS = "stock-events/water.json"        # impacts found in the water clip (tools/stock_events.py)
# 30-42 s: storm, rendered: where rain comes from. Strikes: (time, azimuth deg, elevation deg); thunder rolls towards
# the back after each. The 38.7 s strike is overhead. (The free stock lightning clips scouted were too dark to use.)
STRIKES = [(31.0, -30, 38), (33.4, 28, 52), (36.0, -58, 30), (38.7, 5, 80), (40.6, 42, 34)]
CUT_TO_BLACK = 42.0                             # picture and sound cut to nothing
# 42-50 s: one drop
DROP_FALL = (43.4, 46.0)
DROP_HIT = 46.0
# 50-65 s: river gorge. Rock fins and an arch pass close: (time of closest approach, side) with side L, R or UP.
CANYON_ENTRY = 50.0
GORGE_SPEED = 24.0                              # metres per second down the river
GORGE_EXIT = (62.0, 65.0)                       # the walls fall away and the camera climbs into daylight
PASSES = [(51.6, "L"), (53.0, "R"), (54.3, "UP"), (55.6, "L"), (56.8, "R"), (57.9, "UP"),
          (58.9, "L"), (59.7, "R"), (60.4, "UP"), (61.0, "L")]
PASS_SPEED = GORGE_SPEED                        # metres per second, relative to the camera
PASS_OFFSET = {"L": (-2.6, 0.0, 0.3), "R": (2.6, 0.0, 0.2), "UP": (0.0, 0.0, 2.6)}
OPEN = (61.5, 64.0)                             # (unused while FULL_FRAME) the frame grows from 2.39:1 to 16:9
SCOPE = 2.39
# 65-79 s: valleys (stock aerials), the river winding through
VALLEYS = (65.0, 79.0)
# 79-86.2 s: orbit, real footage: the sun breaks over the Earth's edge at 82 s; it fades out as the sun flares
ORBIT = (79.0, 86.2)
SUN_CREST = 82.0
FADE_OUT = (85.7, 86.2)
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
    """Frame number inside a scene's render (1-based) for film time t."""
    return int(round((t - SCENES[name][0]) * FPS)) + 1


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
