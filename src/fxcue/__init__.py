"""fxcue: turn a video into a timestamped, explained effects plan."""

from .media import MediaError
from .models import AUDIO_EFFECTS, EFFECTS, SCHEMA_VERSION, VISUAL_EFFECTS, Cue, Event, Plan

__version__ = "0.1.0"

__all__ = [
    "AUDIO_EFFECTS",
    "EFFECTS",
    "SCHEMA_VERSION",
    "VISUAL_EFFECTS",
    "Cue",
    "Event",
    "MediaError",
    "Plan",
    "__version__",
]
