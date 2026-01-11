"""Invoke tasks for WinRice development."""

from invoke import task
from invoke.context import Context


@task
def generate(c: Context) -> None:
    """Generate code from settings schema."""
    c.run("python generate.py")


@task
def lint(c: Context) -> None:
    """Run linting and formatting."""
    c.run("ruff check --fix .")
    c.run("ruff format .")


@task
def typecheck(c: Context) -> None:
    """Run type checking."""
    c.run("mypy winrice/")


@task
def test(c: Context) -> None:
    """Run tests."""
    c.run("pytest tests/ -v")


@task(pre=[generate, lint, typecheck, test])
def check(c: Context) -> None:
    """Run all checks (generate, lint, typecheck, test)."""
    print("All checks passed!")


@task
def build(c: Context) -> None:
    """Build executable with PyInstaller."""
    c.run("pyinstaller --onefile --windowed --name WinRice winrice/main.py")


@task
def clean(c: Context) -> None:
    """Clean build artifacts."""
    import shutil
    from pathlib import Path

    dirs_to_clean = ["build", "dist", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"]
    for dir_name in dirs_to_clean:
        for path in Path(".").rglob(dir_name):
            if path.is_dir():
                shutil.rmtree(path)
                print(f"Removed: {path}")

    for spec_file in Path(".").glob("*.spec"):
        spec_file.unlink()
        print(f"Removed: {spec_file}")


@task
def init(c: Context) -> None:
    """Initialize development environment."""
    c.run("pip install -e .[dev]")
    print("Development environment initialized.")
