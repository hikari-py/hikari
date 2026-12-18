# Copyright (c) 2020 Nekokatt
# Copyright (c) 2021-present davfsa
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
"""Documentation pages generation."""

from __future__ import annotations

import os
import pathlib
import re

from pipelines import config
from pipelines import nox

_TOWNCRIER_DRAFT_PATH = pathlib.Path(config.ARTIFACT_DIRECTORY, "towncrier_draft.md")


def _prepare(session: nox.Session) -> None:
    session.env["DOCS_OUTPUT_PATH"] = str(config.DOCUMENTATION_OUTPUT_PATH)

    packages = sorted(".".join(path.parent.parts) for path in pathlib.Path(config.MAIN_PACKAGE).rglob("__init__.py"))
    session.env["DOCS_PACKAGES_REGEX"] = f"^({'|'.join(map(re.escape, packages))})$"

    if "--no-refs" in session.posargs:
        session.env["ENABLE_MKDOCSTRINGS"] = "false"

    nox.sync(session, self=True, groups=["mkdocs"])

    # Included by docs/changelog.md, which silently skips the include if the file is missing
    _TOWNCRIER_DRAFT_PATH.unlink(missing_ok=True)
    has_fragments = any(not path.name.startswith(".") for path in pathlib.Path("changes").iterdir())

    if has_fragments or os.environ.get("READTHEDOCS_VERSION_NAME", "master") == "master":
        _TOWNCRIER_DRAFT_PATH.parent.mkdir(parents=True, exist_ok=True)

        with _TOWNCRIER_DRAFT_PATH.open("w") as fp:
            session.run("towncrier", "build", "--draft", stdout=fp, stderr=None)


@nox.session()
def docs(session: nox.Session) -> None:
    """Generate docs using zensical."""
    _prepare(session)

    session.run("zensical", "build")


@nox.session()
def docs_serve(session: nox.Session) -> None:
    """Start an HTTP server that serves the generated docs in real time."""
    _prepare(session)

    session.run("zensical", "serve")
