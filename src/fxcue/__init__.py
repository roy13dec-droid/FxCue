"""fxcue: turn a video into a timestamped, explained effects plan."""

from .media import MediaError
from .models import AUDIO_EFFECTS, EFFECTS, SCHEMA_VERSION, VISUAL_EFFECTS, Cue, Event, Plan

__version__ = "0.1.1"

from .core import plan, register_detector, unregister_detector  # noqa: E402
from .detectors import Detector, Media  # noqa: E402
from .rules import Rule  # noqa: E402
from .styles import STYLES, Style  # noqa: E402

__all__ = [
    "AUDIO_EFFECTS",
    "EFFECTS",
    "SCHEMA_VERSION",
    "VISUAL_EFFECTS",
    "STYLES",
    "Cue",
    "Detector",
    "Event",
    "Media",
    "MediaError",
    "Plan",
    "Rule",
    "Style",
    "__version__",
    "plan",
    "register_detector",
    "unregister_detector",
]
