"""Loader for params.yaml. Returns a flat dict for easy access by all other modules."""
from pathlib import Path
import yaml

HERE = Path(__file__).parent
YAML_PATH = HERE / "params.yaml"


def load():
    """Return the full params.yaml as a nested dict."""
    with open(YAML_PATH) as f:
        return yaml.safe_load(f)


def get_value(d, dotted_path):
    """Look up a deep key with dot-syntax, return its 'value' field.

    >>> get_value(load(), 'table_I.Vpi_O_L')
    5.4
    """
    parts = dotted_path.split(".")
    node = d
    for p in parts:
        node = node[p]
    return node.get("value", node) if isinstance(node, dict) else node


def get_entry(d, dotted_path):
    """Return the full entry dict (value/unit/role/tolerance/...) at dotted_path."""
    parts = dotted_path.split(".")
    node = d
    for p in parts:
        node = node[p]
    return node


def iter_outputs(d):
    """Yield (dotted_path, entry) for every leaf with role == 'OUTPUT' or 'DERIVED'."""
    def walk(node, prefix):
        if isinstance(node, dict):
            if "role" in node and node["role"] in ("OUTPUT", "DERIVED"):
                yield prefix, node
            else:
                for k, v in node.items():
                    yield from walk(v, f"{prefix}.{k}" if prefix else k)
    yield from walk(d, "")
