"""The settings file."""
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

PATH = Path.home() / ".config" / "chutki" / "config.json"
TRIGGERS = ("snap", "double_snap", "clap", "double_clap", "triple_clap")


@dataclass
class Config:
    enabled: bool = True
    sensitivity: float = 0.5
    start_at_login: bool = False
    hide_mic_icon: bool = False
    actions: dict = field(default_factory=lambda: dict.fromkeys(TRIGGERS))


def load(path=PATH):
    """Read settings, falling back to the default for anything unusable."""
    cfg = Config()
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return cfg
    if not isinstance(data, dict):
        return cfg
    for name in ("enabled", "start_at_login", "hide_mic_icon"):
        if isinstance(data.get(name), bool):
            setattr(cfg, name, data[name])
    level = data.get("sensitivity")
    if isinstance(level, (int, float)) and 0 <= level <= 1:
        cfg.sensitivity = float(level)
    actions = data.get("actions")
    if isinstance(actions, dict):
        for trigger in TRIGGERS:
            if isinstance(actions.get(trigger), str):
                cfg.actions[trigger] = actions[trigger]
    return cfg


def save(cfg, path=PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(asdict(cfg), indent=2))
    temp.replace(path)
