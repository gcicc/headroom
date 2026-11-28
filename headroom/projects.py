"""Which of Greg's live projects a model would feed, by Hub task (pipeline_tag).

Seeded from lanes.toml (2026-09) and updated for the 2026-11-27 portfolio review: archived
projects (robot-dog, indoor-drone) are dropped. Public by Greg's decision (SPEC Q3): project
names may appear on the page, with greg-voice billed as "g-voice" (Greg, 2026-11-27). Edit
this map when projects start or stop.
"""

TASK_PROJECTS: dict[str, list[str]] = {
    "text-to-speech": ["g-voice", "mini-reachy"],
    "automatic-speech-recognition": ["g-voice", "transcripts"],
    "robotics": ["mini-reachy"],
    "text-generation": ["mini-reachy"],
    "image-text-to-text": ["mini-reachy", "photo-tools"],
    "sentence-similarity": ["music-appreciation", "bible-study"],
    "feature-extraction": ["music-appreciation", "bible-study"],
    "text-to-image": ["comfy-what", "art-related"],
    "image-to-image": ["photo-tools", "comfy-what"],
    "text-classification": ["gfinance2"],
    "time-series-forecasting": ["portfolio-dashboard"],
}

TASK_LABEL: dict[str, str] = {
    "text-to-speech": "Speech synthesis",
    "automatic-speech-recognition": "Speech to text",
    "robotics": "Robotics",
    "text-generation": "Text generation",
    "image-text-to-text": "Vision-language",
    "sentence-similarity": "Embeddings",
    "feature-extraction": "Embeddings",
    "text-to-image": "Image generation",
    "image-to-image": "Image editing",
    "text-classification": "Classification",
    "time-series-forecasting": "Forecasting",
    "any-to-any": "Any-to-any",
    "text-to-video": "Video generation",
    "image-to-video": "Video generation",
    "image-to-3d": "3D",
    "text-to-audio": "Audio generation",
}


def label(task: str | None) -> str:
    if not task:
        return "Untagged"
    return TASK_LABEL.get(task, task.replace("-", " ").capitalize())
