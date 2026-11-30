"""Values read from the environment and from ``config/settings/.env``."""
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent / ".env"
DEFAULT_ENV_ID = "local"
DEFAULT_REDIS_URL = "redis://localhost:6379/0"


def load_env_file(path: Path) -> None:
    """Put ``KEY=value`` lines of the file into ``os.environ``.

    Variables that are already set in the real environment win over the file.
    """
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env_file(ENV_FILE)

BLOG_ENV_ID = os.environ.get("BLOG_ENV_ID", DEFAULT_ENV_ID)
BLOG_REDIS_URL = os.environ.get("BLOG_REDIS_URL", DEFAULT_REDIS_URL)

# manage.py, wsgi, asgi and celery.py all choose the settings module from here.
SETTINGS_MODULE = f"config.settings.{BLOG_ENV_ID}"
