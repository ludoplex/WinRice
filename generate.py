#!/usr/bin/env python3
"""
Code generator for WinRice.

Reads settings_schema.yaml and generates:
  - winrice/core/models.py (Pydantic models)
  - winrice/gui/widgets.py (Tkinter widget factories) [Phase 2]
  - winrice/system/settings.py (Registry/API operations) [Phase 2]

Usage:
    python generate.py
    invoke generate
"""

from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader


def load_schema(path: str = "settings_schema.yaml") -> dict:
    """Load and parse the settings schema YAML file."""
    schema_path = Path(path)
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {path}")

    with open(schema_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_jinja_env() -> Environment:
    """Configure Jinja2 environment with custom filters."""
    env = Environment(
        loader=FileSystemLoader("templates"),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    return env


def generate_models(env: Environment, schema: dict) -> None:
    """Generate Pydantic models from schema."""
    template = env.get_template("models.py.jinja")
    output = template.render(categories=schema["categories"])

    output_path = Path("winrice/core/models.py")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    print(f"Generated: {output_path}")


def generate_widgets(env: Environment, schema: dict) -> None:
    """Generate Tkinter widget factories from schema."""
    template_path = Path("templates/widgets.py.jinja")
    if not template_path.exists():
        print("Skipping widgets.py (template not found)")
        return

    template = env.get_template("widgets.py.jinja")
    output = template.render(categories=schema["categories"])

    output_path = Path("winrice/gui/widgets.py")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    print(f"Generated: {output_path}")


def generate_settings(env: Environment, schema: dict) -> None:
    """Generate system settings appliers from schema."""
    template_path = Path("templates/settings.py.jinja")
    if not template_path.exists():
        print("Skipping settings.py (template not found)")
        return

    template = env.get_template("settings.py.jinja")
    output = template.render(categories=schema["categories"])

    output_path = Path("winrice/system/settings.py")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    print(f"Generated: {output_path}")


def ensure_init_files() -> None:
    """Create __init__.py files for all packages."""
    packages = [
        "winrice",
        "winrice/core",
        "winrice/gui",
        "winrice/system",
        "winrice/lib",
    ]
    for package in packages:
        init_path = Path(package) / "__init__.py"
        init_path.parent.mkdir(parents=True, exist_ok=True)
        if not init_path.exists():
            init_path.write_text('"""WinRice package."""\n', encoding="utf-8")
            print(f"Created: {init_path}")


def main() -> None:
    """Main entry point for code generation."""
    print("WinRice Code Generator")
    print("=" * 40)

    # Load schema
    schema = load_schema()
    print(f"Loaded schema with {len(schema['categories'])} categories")

    # Setup Jinja2
    env = setup_jinja_env()

    # Ensure package structure
    ensure_init_files()

    # Generate code
    generate_models(env, schema)
    generate_widgets(env, schema)
    generate_settings(env, schema)

    print("=" * 40)
    print("Code generation complete!")


if __name__ == "__main__":
    main()
