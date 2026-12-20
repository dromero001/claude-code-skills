import os

import yaml_lite


def load(path="config/default.yaml"):
    raw = yaml_lite.read(path)
    return {
        "port": int(os.environ.get("APP_PORT", raw.get("port", 8080))),
        "cache_ttl_seconds": int(raw.get("cache_ttl_seconds", 300)),
        "upstream_url": raw["upstream_url"],
    }
