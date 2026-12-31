"""Guard test for ``pyproject.toml`` package metadata.

Hermetic: no network, no Ollama. Reads the checked-in ``pyproject.toml`` only
and asserts the trove classifiers are truthful (each one a valid, known Trove
classifier; nothing claimed that cannot be supported) and that the version
carriers stay in sync.
"""

from pathlib import Path

import nemesis
import tomllib

_PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"

# Truthful Trove baseline: only classifiers this package can honestly claim.
# Pure stdlib, console script, requires-python >= 3.11; CI covers 3.11 and 3.14.
_TRUTHFUL_CLASSIFIERS = {
    "Development Status :: 4 - Beta",
    "Environment :: Console",
    "Intended Audience :: Developers",
    "Intended Audience :: Information Technology",
    "Operating System :: OS Independent",
    "Programming Language :: Python",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
    "Topic :: Security",
    "Topic :: Software Development :: Testing",
}


def _load_project():
    with _PYPROJECT.open("rb") as fh:
        return tomllib.load(fh)["project"]


def test_pyproject_name_and_version():
    project = _load_project()
    assert project["name"] == "nemesis-harness"
    assert project["version"] == nemesis.__version__ == "0.25.0"


def test_pyproject_classifiers_are_truthful_trove():
    project = _load_project()
    classifiers = project["classifiers"]
    assert isinstance(classifiers, list) and classifiers
    assert all(isinstance(c, str) and c for c in classifiers)
    assert len(set(classifiers)) == len(classifiers)  # no duplicates
    unknown = set(classifiers) - _TRUTHFUL_CLASSIFIERS
    assert not unknown, f"non-truthful/unknown classifiers: {sorted(unknown)}"
    # License is declared via license.text (PEP 639); no deprecated License :: trove classifier.
    assert not any(c.startswith("License ::") for c in classifiers)


def test_pyproject_requires_python():
    project = _load_project()
    assert project["requires-python"] == ">=3.11"
    assert project["license"]["text"] == "MIT"
