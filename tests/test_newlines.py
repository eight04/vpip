import os
from pathlib import Path

import pytest

from vpip import dependency, pip_api


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
@pytest.mark.parametrize("name,content", [
    ("requirements.txt", b"foo==1.0\n"),
    ("setup.cfg", b"[options]\ninstall_requires =\n    foo~=1.0\n"),
    ("requirements-lock.txt", b"foo==1.0\nbar==1.0"),
])
def test_preserve_newlines(tmp_path, monkeypatch, newline, name, content):
    monkeypatch.chdir(tmp_path)
    path = Path(name)
    path.write_bytes(content.replace(b"\n", newline))

    if name == dependency.LOCK_FILE:
        monkeypatch.setattr(pip_api, "freeze", lambda **kw: ["foo==2.0", "bar==1.0"])
        dependency.update_lock()
    elif name == "setup.cfg":
        dependency.add_prod({"foo": "2.0"})
    else:
        dependency.add_dev({"foo": "2.0"})

    data = path.read_bytes()
    assert b"2.0" in data
    assert newline in data
    assert b"\r" not in data.replace(newline, b"")
    assert b"\n" not in data.replace(newline, b"")
    assert data.endswith(newline) == content.endswith(b"\n")


@pytest.mark.parametrize("initial", [None, b"", b"foo==1.0"])
def test_default_newlines(tmp_path, monkeypatch, initial):
    monkeypatch.chdir(tmp_path)
    path = Path("requirements.txt")
    if initial is not None:
        path.write_bytes(initial)
    dependency.add_dev({"foo": "2.0"})
    assert path.read_bytes() == b"foo==2.0" + os.linesep.encode()
