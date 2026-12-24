# SPDX-License-Identifier: GPL-3.0-or-later
"""Every word of the report has its French: gettext falls back silently."""
import ast
import gettext
import io
import re
import subprocess

from conftest import PKG, SCRIPT


def test_every_string_is_translated_with_its_values(tmp_path):
    mo = tmp_path / "fr.mo"
    subprocess.run(["msgfmt", "-c", "-o", str(mo), str(PKG / "po/fr.po")], check=True)
    french = gettext.GNUTranslations(io.BytesIO(mo.read_bytes()))._catalog
    words = {node.args[0].value for node in ast.walk(ast.parse(SCRIPT.read_text()))
             if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_"}
    assert len(words) > 60
    assert sorted(w for w in words if not french.get(w)) == []
    values = re.compile(r"%\(\w+\)[.\d]*\w").findall
    for word in words:
        assert sorted(values(word)) == sorted(values(french[word])), word
