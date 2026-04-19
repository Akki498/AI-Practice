import os
import yaml

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "templates")

BUILTIN_TEMPLATES = ["functional", "regression", "smoke", "edge", "security"]


def load_template(name: str, custom_yaml: str | None = None) -> str:
    """Return YAML string for the given template name, or custom YAML if provided."""
    if name == "custom":
        if not custom_yaml:
            raise ValueError("Custom template selected but no YAML content provided.")
        # Validate it's parseable
        yaml.safe_load(custom_yaml)
        return custom_yaml

    template_path = os.path.join(TEMPLATES_DIR, f"{name}.yaml")
    if not os.path.exists(template_path):
        raise ValueError(f"Template '{name}' not found. Available: {BUILTIN_TEMPLATES}")

    with open(template_path, "r") as f:
        return f.read()
