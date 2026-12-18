"""Render the SIMULATED test videos (side-on view, phone level with the net).

Each scenario has a known correct outcome, written to tests/videos/<name>.json.
These are drawings, not real footage: a pass here proves the logic, not real-world accuracy.

Usage:  python3 tests/make_scenarios.py            (needs numpy, opencv-python, ffmpeg)
"""
import os, json, math
import numpy as np, cv2, subprocess

W, H, Z, FPS = 640, 360, 2, 30          # scene designed in 320x180 units, drawn at 640x360
G = 900.0                               # gravity in scene units / s^2
SURF = 97                               # ball centre when touching the table (table top at y=100)
OUT = os.path.join(os.path.dirname(__file__), 'videos')
os.makedirs(OUT, exist_ok=True)

def path(wps, speed=300.0):
    out = []
    for (x0, y0), (x1, y1) in zip(wps, wps[1:]):
        dur = max(0.25, abs(x1 - x0) / speed); n = round(dur * FPS)
        vx = (x1 - x0) / dur; vy0 = (y1 - y0 - 0.5 * G * dur * dur) / dur
        for k in range(1, n + 1):
            t = k / FPS; out.append((x0 + vx * t, y0 + vy0 * t + 0.5 * G * t * t))
    return out

def gap(sec): return [None] * round(sec * FPS)
def U(x, y): return (int(round(x * Z)), int(round(y * Z)))

def background():
    bg = np.zeros((H, W, 3), np.uint8); bg[:] = (150, 170, 182)
    bg[int(150 * Z):] = (60, 80, 100)
    cv2.rectangle(bg, U(200, 15), U(300, 55), (235, 235, 235), -1)               # bright window
    cv2.rectangle(bg, U(40, 100), U(280, 103), (150, 70, 30), -1)                # table top (blue)
    cv2.line(bg, U(40, 100), U(280, 100), (240, 240, 240), 2)                    # white edge
    cv2.rectangle(bg, U(40, 103), U(280, 110), (110, 50, 20), -1)
    for lx in (55, 265): cv2.rectangle(bg, U(lx - 1, 110), U(lx + 1, 150), (30, 30, 30), -1)
    cv2.rectangle(bg, U(159, 88), U(161, 100), (45, 45, 50), -1)                 # net
    cv2.line(bg, U(158, 88), U(162, 88), (235, 235, 235), 2)
    return bg

# Standard rallies (L = left player, R = right player). "R misses" = ball flies past the right end.
RALLY_R_MISSES = [(25, 88), (110, SURF), (220, SURF), (305, 85), (100, SURF), (15, 85), (230, SURF), (340, 60)]
RALLY_L_MISSES = [(295, 88), (210, SURF), (100, SURF), (15, 85), (220, SURF), (305, 85), (90, SURF), (-20, 60)]
RALLY_L_DOUBLE = [(25, 88), (110, SURF), (220, SURF), (305, 85), (100, SURF), (60, SURF), (5, SURF - 30)]
RALLY_L_LONG   = [(295, 88), (210, SURF), (100, SURF), (15, 85), (220, SURF), (305, 85), (95, SURF), (15, 85), (345, 75)]

def scenario(name, timeline, expect, desc, effects=None):
    """effects: dict frame_index -> list of effect names"""
    effects = effects or {}
    rng = np.random.default_rng(abs(hash(name)) % 2**32)
    bg = background()
    proc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                             os.path.join(OUT, name + '.mp4')], stdin=subprocess.PIPE)
    prev = None
    for i, b in enumerate(timeline):
        t = i / FPS; fx = effects.get(i, [])
        f = bg.copy()
        for side, cx, shirt in (('L', 20, (225, 225, 225)), ('R', 300, (40, 40, 170))):
            x = cx + 6 * math.sin(t * 2.3 + (0 if side == 'L' else 1.7))
            cv2.rectangle(f, U(x - 9, 60), U(x + 9, 105), shirt, -1)
            cv2.circle(f, U(x, 52), int(7 * Z), (120, 160, 200), -1)
            cv2.rectangle(f, U(x - 7, 105), U(x + 7, 150), (60, 40, 30), -1)
            hand = (x + (12 if side == 'L' else -12), 85 + 6 * math.sin(t * 5 + i % 7))
            cv2.ellipse(f, U(*hand), (int(4 * Z), int(5 * Z)), 0, 0, 360, (30, 30, 150), -1)
        if 'swipe' in fx:   # a racket sweeping right past the ball near the right end
            k = fx.count('swipe')
            cv2.ellipse(f, U(285 - 3 * (i % 10), 82 + 2 * (i % 5)), (int(6 * Z), int(8 * Z)), 0, 0, 360, (30, 30, 160), -1)
        if 'flash' in fx:   # a ball-sized white flash somewhere near the table (false detection)
            fxp = (40 + rng.random() * 240, 75 + rng.random() * 40)
            cv2.circle(f, U(*fxp), int(2.5 * Z), (240, 240, 240), -1)
        if b is not None and 'hide' not in fx:
            p0 = prev if prev is not None else b
            a = np.zeros((H, W), np.float32)
            for s in range(9):
                u = s / 8; x = b[0] + (p0[0] - b[0]) * 0.5 * u; y = b[1] + (p0[1] - b[1]) * 0.5 * u
                m = np.zeros((H, W), np.uint8); cv2.circle(m, U(x, y), int(2.5 * Z), 255, -1, cv2.LINE_AA)
                a = np.maximum(a, m.astype(np.float32) / 255 * (0.55 + 0.45 * (1 - u)))
            f = (f.astype(np.float32) * (1 - a[..., None]) + 238 * a[..., None]).astype(np.uint8)
        prev = b
        for e in fx:
            if e.startswith('light:'):   # overall brightness change (lights, camera exposure)
                g = float(e[6:]); f = np.clip(f.astype(np.float32) * g, 0, 255).astype(np.uint8)
            if e.startswith('shake:'):   # the phone moving
                dx, dy = (float(v) for v in e[6:].split(','))
                f = cv2.warpAffine(f, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        f = cv2.GaussianBlur(f, (3, 3), 0)
        f = np.clip(f.astype(np.int16) + rng.normal(0, 3, f.shape).astype(np.int16), 0, 255).astype(np.uint8)
        proc.stdin.write(f.tobytes())
    proc.stdin.close(); proc.wait()
    json.dump({'name': name, 'desc': desc, 'expect': expect, 'seconds': len(timeline) / FPS, 'kind': 'simulated'},
              open(os.path.join(OUT, name + '.json'), 'w'), indent=1)
    print('made', name)

def tl(*parts):
    out = []
    for p in parts: out += p
    return out

SETUP = gap(4.0)  # time to find the table and learn the background

# expect: list of decisions in order: "L"/"R" = sure point, "?L"/"?R" = unsure (should ask), "-" = none
scenario('01_left_to_right_right_misses', tl(SETUP, path(RALLY_R_MISSES), gap(2.5)), ['L'],
         'Ball travels left->right and back; bounces on both sides; Right misses, ball flies past the right end.')
scenario('02_right_to_left_left_misses', tl(SETUP, path(RALLY_L_MISSES), gap(2.5)), ['R'],
         'Right serves; ball travels right->left first; Left misses, ball flies past the left end.')
scenario('03_two_bounces_one_side', tl(SETUP, path(RALLY_L_DOUBLE), gap(2.5)), ['R'],
         'Left lets the ball bounce twice on their side.')
scenario('04_ball_off_the_table', tl(SETUP, path(RALLY_L_LONG), gap(2.5)), ['R'],
         'Left hits the ball long: it flies past the far end without bouncing.')
base = tl(SETUP, path(RALLY_R_MISSES), gap(2.5))
hide = {i: ['hide'] for i in range(len(SETUP) + 20, len(SETUP) + 26)}           # ball hidden ~0.2s mid-rally
scenario('05_ball_temporarily_hidden', base, ['L'], 'Same as 01 but the ball is invisible for 0.2s mid-rally (behind a racket/player).', hide)
sw = {i: ['swipe'] for i in range(len(SETUP) + 30, len(SETUP) + 42)}
scenario('06_racket_interference', base, ['L'], 'Same as 01 with a racket sweeping close to the ball near the right end.', sw)
lt = {i: ['light:%.2f' % (0.75 + 0.25 * math.sin(i / 6))] for i in range(len(SETUP), len(base))}
scenario('07_lighting_changes', base, ['L'], 'Same as 01 while the overall brightness keeps changing.', lt)
shake_part = gap(2.0)
sh_start = len(SETUP)
cam = tl(SETUP, shake_part, gap(3.0), path(RALLY_R_MISSES), gap(2.5))
shk = {i: ['shake:%.1f,%.1f' % (8 * math.sin(i * 0.9), 6 * math.cos(i * 1.3))] for i in range(sh_start, sh_start + len(shake_part))}
scenario('08_camera_movement', cam, ['L'], 'The phone is moved for 2s (no points allowed), then held still for a normal rally.', shk)
fl = {i: ['flash'] for i in range(0, 300) if i % 3 == 0}
scenario('09_false_detections_no_ball', gap(10.0), [], 'No ball at all: random ball-sized white flashes near the table + moving players. Must give 0 points.', fl)
vanish = tl(SETUP, path([(25, 88), (110, SURF), (220, SURF), (305, 85), (100, SURF)])[:-6], gap(3.0))
scenario('10_ball_vanishes_midrally', vanish, ['?R'],
         'Tracking failure: the ball disappears over Left\'s half and is never seen leaving. Must ASK (unsure), not award.')
