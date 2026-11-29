"""Print an effects plan for a video: python examples/basic.py my_video.mp4"""

import sys

import fxcue

if len(sys.argv) < 2:
    sys.exit("usage: python examples/basic.py VIDEO [STYLE]")

style = sys.argv[2] if len(sys.argv) > 2 else "energetic"
plan = fxcue.plan(sys.argv[1], style=style)
print(f"{len(plan.cues)} cues for a {plan.duration:.1f}s video ({plan.style} style)")
for cue in plan.cues:
    print(f"{cue.time:7.2f}s  {cue.effect:<11} {cue.reason}")
