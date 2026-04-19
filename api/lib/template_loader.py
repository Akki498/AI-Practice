import os
import yaml

# Templates are at repo root /templates/
TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "templates")
BUILTIN = ["functional", "regression", "smoke", "edge", "security"]


def load_template(name: str, custom_yaml: str | None = None) -> str:
    if name == "custom":
        if not custom_yaml:
            raise ValueError("Custom template selected but no YAML content provided.")
        yaml.safe_load(custom_yaml)
        return custom_yaml
    path = os.path.join(TEMPLATES_DIR, f"{name}.yaml")
    if not os.path.exists(path):
        raise ValueError(f"Template '{name}' not found. Available: {BUILTIN}")
    with open(path) as f:
        return f.read()
