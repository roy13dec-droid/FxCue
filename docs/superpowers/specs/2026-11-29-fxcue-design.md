# fxcue — design

Date: 2026-11-29
Status: draft, awaiting approval

## Intent and the why

Beginner video editors don't know where effects should go or which ones to use.
Apps built for beginners (mobile editors, web editors, auto-clippers) could help
them, but working out *where* effects belong is hard for each app to build alone.

**fxcue** is an open-source Python library for those app builders. You give it a
video; it gives back an **effects plan**: a list of timestamped effect cues with
a reason for each. The app decides how to show or apply them.

```
0:12.4  zoom_in     strength 0.8   loud moment
0:31.0  transition  strength 1.0   scene change
0:31.0  whoosh_sfx  strength 0.7   scene change
0:45.2  shake       strength 0.6   bass hit on beat
```

The owner's longer-term aim is a library other projects genuinely depend on,
so developer experience (easy install, clear API, explainable output) matters
as much as the analysis itself.

## Goals

- `pip install fxcue`, then a plan in a few lines of code:
  ```python
  import fxcue
  plan = fxcue.plan("video.mp4", style="energetic")
  for cue in plan.cues:
      print(cue.time, cue.effect, cue.reason)
  plan.save("plan.json")
  ```
- A command line for quick tries: `fxcue video.mp4 -o plan.json`.
- Every cue says *why* it was placed (which detector, which event).
- Pluggable: developers can add their own detectors and rules, so AI-based
  detectors can be added later without changing the core.
- Stable, versioned JSON output any language/app can read.

## Non-goals (v1)

- Rendering a finished video (may come later as an optional preview).
- AI/ML models (speech, vision, humour detection) in the core.
- A GUI or editor.
- Real-time / live processing.

## Anti-goals (failure even if it "works")

- Heavy installs (no PyTorch / GPU requirement in the core).
- Effect spam: plans so dense the result looks worse than no effects.
- Black-box picks with no reason a developer can show or tune.
- Effect names tied to one editor's look; names must be generic so any app can
  map them to its own assets.

## Constraints

- Python 3.10+, Linux/macOS/Windows.
- FFmpeg must be available to read audio from video files (documented clearly;
  `imageio-ffmpeg` as a fallback that bundles a binary — builder's call to confirm).
- Dependencies: PySceneDetect (+ OpenCV headless), librosa, numpy.
- Licence: MIT.

## Approaches considered

1. **Rules + proven tools (chosen).** PySceneDetect for scene changes, librosa
   for loudness peaks and beats; simple, tunable rules turn events into cues.
   Fast, offline, free, explainable. Doesn't understand meaning.
2. **AI models.** Speech/vision models find emphasis or funny moments. Smarter,
   but heavy downloads, slow without a GPU, hard to embed in apps. Deferred:
   the detector plug-in design leaves room for it.
3. **(Earlier) Library renders a finished video.** Rejected by the owner in
   favour of the plan: lighter, works with any app's own rendering.

## How it works

```
video ──► detectors ──► events ──► rules (style) ──► spacing/density pass ──► Plan
```

**Detectors** (each returns `Event(time, kind, strength 0–1, source)`):
- `scenes` — scene changes (PySceneDetect content detector).
- `loudness` — sudden loud peaks relative to the clip's own average (librosa RMS).
- `beats` — music beats and strong onsets (librosa beat/onset tracking).

**Rules** map events to cues, e.g.
- scene change → `transition` + `whoosh_sfx`
- loud peak → `zoom_in` (or `punch_zoom` if very strong)
- strong onset on a beat → `shake` or `flash`

**Styles** are named rule presets: `calm`, `energetic` (default), `vlog`.
A style also sets density: minimum gap between cues and max cues per minute.

**Spacing pass** removes collisions: keeps the strongest cue when two land too
close, never stacks more than one visual effect at once.

**Effect vocabulary (v1):** `transition`, `zoom_in`, `punch_zoom`, `shake`,
`flash`, `whoosh_sfx`, `impact_sfx`. Generic names; apps map them to assets.

## Public API (shape)

- `fxcue.plan(path, style="energetic", detectors=None, rules=None) -> Plan`
- `Plan.cues: list[Cue]`; `Cue(time, duration, effect, strength, reason, source)`
- `Plan.to_dict()`, `Plan.to_json()`, `Plan.save(path)`, `Plan.load(path)`
- JSON includes `"schema_version": 1`, video duration, style used, and cues.
- Extension: `fxcue.register_detector(...)`, custom rule lists passed to `plan()`.

## Quality bar

- A 10-minute 1080p video plans in about a minute or less on an ordinary laptop
  CPU (target, not a hard limit).
- Tests use small synthetic videos generated with FFmpeg (colour cuts, tone
  bursts, click tracks) so expected cue times are known exactly.
- CI on GitHub Actions; published to PyPI; README with a short demo GIF/video.

## Decided by the owner

- Library for app builders (not an end-user app).
- Output is an effects plan, not a rendered video.
- Rules + proven tools approach.

## Claude's calls (owner can change)

- Name `fxcue` (free on PyPI as of 2026-11-29).
- MIT licence, Python 3.10+.
- Effect vocabulary, the three styles, and density defaults above.
- CLI included in v1.

## Left to the builder

- Exact detector thresholds and default density numbers (tuned on test clips).
- Internal module layout.
- Whether to bundle FFmpeg via `imageio-ffmpeg` or require a system install.
