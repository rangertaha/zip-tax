from importlib.metadata import version as _version

project = "zip-tax"
author = "Rangertaha"
copyright = "2014, Rangertaha"
release = _version("zip-tax")
version = release

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
autodoc_member_order = "bysource"
autodoc_typehints = "description"
html_theme = "furo"
html_title = f"zip-tax {release}"
myst_heading_anchors = 2
