"""Simple YAML parsing helpers."""

import yaml


def load_yaml(path):
    with open(path) as fh:
        return yaml.safe_load(fh)


def dump_yaml(obj, path):
    with open(path, "w") as fh:
        yaml.safe_dump(obj, fh)
