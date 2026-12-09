"""Load a tool from a skill folder (the folder names have hyphens)."""

import importlib.util
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "runtime", "founder-skill"))
SKILLS_DIR = os.path.join(ROOT, "skills")


def load(folder, name):
    path = os.path.join(SKILLS_DIR, folder, name + ".py")
    spec = importlib.util.spec_from_file_location("founder_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def example(folder, name):
    return os.path.join(SKILLS_DIR, folder, name)
