# Contributing to fxcue

Thanks for helping! Good first contributions:

- a new **style** in `src/fxcue/styles.py`
- a new **detector** in `src/fxcue/detectors/`
- better default thresholds, backed by a test clip
- docs and examples

## Set up

```bash
git clone https://github.com/roy13dec-droid/fxcue && cd fxcue
pip install -e ".[dev]"
pytest
```

You need FFmpeg (system install or the bundled `imageio-ffmpeg`).

## Rules of the road

- **Tests first.** Tests use tiny synthetic videos generated with FFmpeg in
  `tests/conftest.py`, so the expected cut, burst and beat times are known exactly.
  Add a fixture rather than committing video files.
- **Keep the core light.** No PyTorch or GPU dependencies in the core package.
  Heavy detectors belong in optional extras or separate packages.
- **Every cue needs a reason.** Developers show these reasons to their users.
- **Don't spam effects.** Defaults should look good to a beginner, not maximise cue count.
- Changing the JSON format means bumping `SCHEMA_VERSION`.
