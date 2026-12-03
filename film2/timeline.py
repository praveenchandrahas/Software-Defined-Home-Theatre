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
DUR = 109.0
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
    "echo": (5.0, 16.6, "eevee"),       # the room; the drop lifts off the screen; the camera tilts up into the ceiling dark
    "rise": (16.2, 27.4, "cycles"),     # up through the night rain into the cloud base           (join in the dark)
    "sky": (26.8, 44.0, "cycles"),      # inside the storm; the drop forms and falls; we fall with it into the river (join in cloud)
    "gorge": (43.6, 58.6, "cycles"),    # surfacing downstream, through the canyon                (join in the spray)
    "sea": (58.2, 76.6, "cycles"),      # out of the gorge's haze onto the sea at sunset; up into the cloud layer (join in haze)
    "space": (76.2, 84.0, "cycles"),    # above the clouds to the edge of space; sunrise; the dive  (join in cloud)
    "landing": (85.5, 99.0, "eevee"),   # the drop comes home (no overlap on purpose: 84-85.5 s is a black, silent beat
                                        # after space's FADE_OUT; assemble.py leaves frames with no scene black)
    "title": (98.4, 109.0, "cycles"),   # the droplets gather into a point, a line of light, the name (join: points on black)
}
# Stock: (name, Pexels id, film start, film end, in-point in the clip)
# (name, Pexels id, film start, film end, in-point in the clip[, white in nits / 100, cool grade, highlight boost in nits])
# The orbit clip is NASA footage (id 30623 is NASA SVS's page for the station's 4K camera), fetched from archive.org.
STOCK = []          # one continuous camera move cannot cut to footage (M1.3's clips: see stock.json and the plan doc)
# Candidate water clips and how their drops land (for tools/stock_events.py): (Pexels id, in-point, mode)
WATER_CANDIDATES = [(16392053, 4.0, "point"), (16478161, 0.2, "novel")]

# 0-5 s: black (was 8 s; the author: too long with nothing to hear)
TICK_L = 2.0
AIR = (2.5, 5.6)
# 5-15 s: echoes. Each ping comes from a speaker; the wave is drawn 100x slower than sound.
PINGS = [(5.6, "C"), (7.9, "FL"), (9.9, "FR"), (11.6, "TFL"), (13.2, "SR")]
GLINT = (14.0, 16.0)                            # the drop lifts off the screen and rises to the ceiling; the camera follows
TILT = (14.3, 16.4)                             # the camera tilts up after it, into the dark above the ceiling
PLINKS = [14.0, 43.0, 87.0]                     # the drop's plink: leaving the screen, landing on the river, coming home
WAVE_SPEED = 3.43                               # metres per second on screen
ROOM = dict(width=3.0, depth=3.4, height=2.7, seat=(0.0, 0.0, 1.05), front=2.4)   # front wall 2.4 m ahead
SPEAKER_DIST = 2.2                              # metres from the seat, for drawing the ping sources
# 16-27 s: rising through the night rain into the cloud base
RAIN = (16.0, 33.0)                             # rain falls past us as we rise, building to a downpour under the storm
CLOUD_BASE_AT = 26.6                            # the camera enters the cloud
WATER_EVENTS = "stock-events/water.json"        # impacts found in the water clip (tools/stock_events.py)
# 27-39 s: storm, rendered: where rain comes from. Strikes: (time, azimuth deg, elevation deg); thunder rolls towards
# the back after each. The 38.7 s strike is overhead. (The free stock lightning clips scouted were too dark to use.)
STRIKES = [(28.0, -30, 38), (30.4, 28, 52), (33.0, -58, 30), (35.7, 5, 80), (37.6, 42, 34)]
CUT_TO_BLACK = None                             # (no cut to black in the continuous version)
# 37.8-43 s: the drop falls out of the cloud and we fall with it
DROP_FALL = (37.8, 43.0)
OUT_OF_CLOUD = 39.2                             # below the cloud base: the river far below
DROP_HIT = 43.0                                 # the drop hits the river; the camera plunges after it
# 43.6-58.6 s: river gorge. Rock fins and an arch pass close: (time of closest approach, side) with side L, R or UP.
# (Same 15 s as M1.2, 6.4 s earlier, so its frames carry over.)
CANYON_ENTRY = 43.6
GORGE_SPEED = 24.0                              # metres per second down the river
GORGE_EXIT = (55.6, 58.6)                       # the walls fall away into bright haze over wide water
PASSES = [(t - 6.4, s) for t, s in [(51.6, "L"), (53.0, "R"), (54.3, "UP"), (55.6, "L"), (56.8, "R"), (57.9, "UP"),
                                     (58.9, "L"), (59.7, "R"), (60.4, "UP"), (61.0, "L")]]
PASS_SPEED = GORGE_SPEED                        # metres per second, relative to the camera
PASS_OFFSET = {"L": (-2.6, 0.0, 0.3), "R": (2.6, 0.0, 0.2), "UP": (0.0, 0.0, 2.6)}
OPEN = (58.5, 61.0)                             # (unused while FULL_FRAME) the frame grows from 2.39:1 to 16:9
SCOPE = 2.39
# 58.6-76.6 s: the sea at sunset, then rising with the warm air into the cloud layer
VALLEYS = (58.6, 76.2)                          # (name kept for the sound bus: the open-air bed)
SEA_SLOW = (61.0, 68.0)                         # from the gorge's 24 m/s down to a glide
CLIMB = (69.0, 76.4)                            # the camera tilts up and climbs; into the cloud layer at the end
# 76.6-84 s: the edge of space. The sun breaks over the Earth's edge at 79 s; at 82 s the camera turns down and dives
ORBIT = (76.6, 84.0)
SUN_CREST = 79.0
DIVE = (82.0, 84.0)
FADE_OUT = (83.4, 84.0)
SILENCE = (84.0, 87.0)                          # digital zero; from 85.5 s the drop is seen falling in silence
# 85.5-99 s: the landing. The drop hits the glass, four rings spread (a solo thump each), the fifth bursts.
HIT = 87.0
RINGS = [88.0, 88.75, 89.5, 90.25]             # solo thumps: nothing else sounds
BURST = 91.0
THUMPS = RINGS + [BURST + 0.75 * k for k in range(8)]
# 98.4-109 s: the title. The last droplets are drawn into one point of light (the drop, home); a beat; the point
# stretches into a horizon line (the colours of the Earth's edge at sunrise); WAVEFRONT rises out of the line on a deep
# thump and a wide chord; the subtitle, then the tagline; the line draws back into the point and goes out.
BRAND = "WAVEFRONT"
SUBTITLE = "A SOFTWARE DEFINED HOME THEATRE"
TAGLINE = "Immerse your senses"
GATHER = (99.4, 101.0)                          # the droplets are drawn in to the centre
POINT = 101.0                                   # one point of light; the drop's plink; a held breath until the line
LINE = (101.6, 103.0)                           # the point stretches into a line across the screen
NAME = (102.8, 103.8)                           # the name rises out of the line
NAME_HIT = 103.4                                # the thump and the chord
SUB_IN = (104.4, 105.2)
TAG_IN = (105.6, 106.4)
LIGHT_OUT = 107.0                               # the line draws back into the point, which goes out
COLLAPSE = (107.0, 107.7)
TICK_R = 108.0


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
