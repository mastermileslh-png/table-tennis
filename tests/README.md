# Tests

All of these use **simulated** videos (drawn by a script), not real footage.
A pass shows the scoring logic behaves correctly. It does not prove it works on your table, in your lighting.

## Run them

Needs Python 3 with numpy and opencv-python, Node.js and ffmpeg.

```
python3 tests/make_scenarios.py      # draws the 10 test videos into tests/videos/ (about 35 s)
node tests/run_scenarios.js          # runs the app's own tracking + scoring code on each one
node tests/run_scenarios.js 05_ 3    # just scenarios starting "05_", 3 times each
VERBOSE=1 node tests/run_scenarios.js 01_   # show every bounce / hit / decision
```

`?L` / `?R` in an expected result means the app must **ask** (not award) and suggest that player.

| # | Scenario | Correct result |
|---|----------|----------------|
| 01 | Left to right, Right misses | point Left |
| 02 | Right to left, Left misses | point Right |
| 03 | Two bounces on one side | point Right |
| 04 | Ball off the table | point Right |
| 05 | Ball hidden for a moment | point Left |
| 06 | Racket in front of the ball | point Left |
| 07 | Lighting changes | point Left |
| 08 | Phone knocked / moved | point Left |
| 09 | No ball, just movement and white things | no points |
| 10 | Ball vanishes mid-rally | ask, suggesting Right |

You can also play any of these videos in the app itself: Settings → Debugging and testing → Load a video.
