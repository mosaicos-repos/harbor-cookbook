import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_recipes import validate_recipes


class RecipeValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.recipe = self.repo / "harbor_cookbook/recipes/example"
        self.recipe.mkdir(parents=True)
        (self.recipe.parent / "registry.json").write_text(
            json.dumps(
                {
                    "git_url": "https://example.com/cookbook.git",
                    "recipes": [{"name": "example", "path": "recipes/example"}],
                }
            )
        )
        self.write("environment/Dockerfile")

    def write(self, filename, content=""):
        path = self.recipe / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_flat_recipe_still_requires_instructions_and_verifier(self):
        self.write("task.toml")
        errors = validate_recipes(self.repo)
        self.assertTrue(any("missing instruction.md" in error for error in errors))
        self.assertTrue(any("missing tests/test.sh" in error for error in errors))
        self.write("instruction.md")
        self.write("tests/test.sh")
        self.assertEqual(validate_recipes(self.repo), [])

    def test_multi_step_uses_each_declared_steps_files(self):
        self.write(
            "task.toml", '[[steps]]\nname = "first"\n[[steps]]\nname = "second"\n'
        )
        for step in ["first", "second"]:
            self.write(f"steps/{step}/instruction.md")
            self.write(f"steps/{step}/tests/test.sh")
        self.assertEqual(validate_recipes(self.repo), [])
        (self.recipe / "steps/second/tests/test.sh").unlink()
        self.assertEqual(len(validate_recipes(self.repo)), 1)
        self.assertIn(
            "steps/second: missing tests/test.sh", validate_recipes(self.repo)[0]
        )

    def test_invalid_duplicate_or_empty_steps_cannot_skip_validation(self):
        self.write("steps/first/instruction.md")
        self.write("steps/first/tests/test.sh")
        for task, expected in [
            ("steps = []", "steps must be a nonempty list"),
            ('[[steps]]\nname = "../outside"', "invalid or duplicate step name"),
            (
                '[[steps]]\nname = "first"\n[[steps]]\nname = "first"',
                "invalid or duplicate step name",
            ),
        ]:
            with self.subTest(task=task):
                self.write("task.toml", task)
                errors = validate_recipes(self.repo)
                self.assertEqual(len(errors), 1)
                self.assertIn(expected, errors[0])


if __name__ == "__main__":
    unittest.main()
