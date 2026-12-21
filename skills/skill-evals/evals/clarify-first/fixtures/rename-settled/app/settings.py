import tomllib


def load(path):
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return {"timeout": data.get("timeout", 30)}
