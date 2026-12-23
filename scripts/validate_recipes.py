"""Validate the registered flat and multi-step recipe layouts."""

import json
import sys
import tomllib
from pathlib import Path


def validate_recipes(repo: Path) -> list[str]:
    cookbook = repo / "harbor_cookbook"
    recipes = cookbook / "recipes"
    errors: list[str] = []

    def require(directory: Path, filename: str) -> None:
        if not (directory / filename).is_file():
            errors.append(f"{directory.relative_to(repo)}: missing {filename}")

    directories = [directory for directory in recipes.iterdir() if directory.is_dir()]
    for directory in directories:
        task_path = directory / "task.toml"
        if not task_path.is_file():
            continue
        require(directory, "environment/Dockerfile")
        try:
            task = tomllib.loads(task_path.read_text())
        except tomllib.TOMLDecodeError as error:
            errors.append(f"{task_path.relative_to(repo)}: {error}")
            continue
        if "steps" not in task:
            require(directory, "instruction.md")
            require(directory, "tests/test.sh")
            continue
        steps = task["steps"]
        if not isinstance(steps, list) or not steps:
            errors.append(f"{directory.name}: steps must be a nonempty list")
            continue
        names: set[str] = set()
        for step in steps:
            name = step.get("name") if isinstance(step, dict) else None
            if (
                not isinstance(name, str)
                or not name
                or name in {".", ".."}
                or "/" in name
                or "\\" in name
                or name in names
            ):
                errors.append(
                    f"{directory.name}: invalid or duplicate step name {name!r}"
                )
                continue
            names.add(name)
            require(directory / "steps" / name, "instruction.md")
            require(directory / "steps" / name, "tests/test.sh")

    registry = json.loads((recipes / "registry.json").read_text())
    if not registry.get("git_url"):
        errors.append("registry.json is missing git_url")
    registered = {recipe["name"] for recipe in registry["recipes"]}
    for directory in directories:
        if directory.name not in registered:
            errors.append(f"recipe {directory.name!r} has no registry entry")
    for recipe in registry["recipes"]:
        if not (cookbook / recipe["path"]).is_dir():
            errors.append(
                f"registry entry {recipe['name']!r} points to a nonexistent path"
            )
    return errors


if __name__ == "__main__":
    errors = validate_recipes(Path(__file__).resolve().parents[1])
    for error in errors:
        print(f"ERROR: {error}")
    if not errors:
        print("Recipe structure and registry validation passed")
    sys.exit(bool(errors))
