"""Sphinx configuration for Contacts API documentation."""

import os
import sys

sys.path.insert(0, os.path.abspath("../.."))

project = "Contacts API"
copyright = "2025, Student"
author = "Student"
release = "2.0.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

templates_path = ["_templates"]
exclude_patterns = []

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]

autodoc_member_order = "bysource"
napoleon_google_docstring = True
napoleon_numpy_docstring = False
