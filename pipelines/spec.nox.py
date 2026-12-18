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
from __future__ import annotations

import pathlib
import urllib.request

from pipelines import nox

# Bump to pick up spec changes: git ls-remote https://github.com/discord/discord-api-spec.git refs/heads/main
DISCORD_API_SPEC_SHA = "1d9e9cc2ed937baa4d584a1d0fdc885979ea78cf"
DISCORD_API_SPEC_URL = (
    f"https://raw.githubusercontent.com/discord/discord-api-spec/{DISCORD_API_SPEC_SHA}/specs/openapi_preview.json"
)


@nox.session()
def spec_check(session: nox.Session) -> None:
    """Check hikari's models against Discord's OpenAPI spec."""
    nox.sync(session, self=True)
    spec_path = pathlib.Path(session.create_tmp(), f"openapi_preview-{DISCORD_API_SPEC_SHA}.json")
    if not spec_path.exists():
        urllib.request.urlretrieve(DISCORD_API_SPEC_URL, spec_path)

    session.run("python", "scripts/spec_check.py", str(spec_path))
