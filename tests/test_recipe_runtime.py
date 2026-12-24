import unittest
from pathlib import Path

from harbor.models.task.task import Task


class RecipeRuntimeTests(unittest.TestCase):
    def test_registered_tasks_load_with_the_installed_harbor(self):
        recipes = Path(__file__).resolve().parents[1] / "harbor_cookbook/recipes"
        loaded = {}
        for directory in sorted(recipes.iterdir()):
            if not (directory / "task.toml").is_file():
                continue
            with self.subTest(recipe=directory.name):
                loaded[directory.name] = Task(directory)

        self.assertTrue(loaded["multi-step"].has_steps)


if __name__ == "__main__":
    unittest.main()
