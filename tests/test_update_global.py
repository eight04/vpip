import json
from argparse import Namespace
from pathlib import Path
from unittest.mock import Mock

import pytest

from vpip import pip_api, venv
from vpip.commands import install, update


@pytest.mark.parametrize("latest", [False, True])
def test_only_update_outdated_global_packages(tmp_path, monkeypatch, latest):
    monkeypatch.setattr(venv, "GLOBAL_FOLDER", str(tmp_path))
    for name in ("current", "tool[extra]", "major"):
        (tmp_path / name).mkdir()
    monkeypatch.setattr(pip_api, "get_pkg_info", lambda name: Namespace(version="1.0"))
    install_global = Mock()
    monkeypatch.setattr(install, "install_global", install_global)

    def check(cmd, capture):
        assert capture and {"--dry-run", "--no-deps", "--upgrade"} <= set(cmd)
        name = Path(venv.get_active_venv()).name
        if name == "current" or (name == "major" and "major~=1.0" in cmd):
            return ['{"install": []}']
        metadata = {"name": name.split("[")[0], "version": "2.0" if latest else "1.1"}
        return [json.dumps({"install": [{"metadata": metadata}]})]

    monkeypatch.setattr(pip_api, "execute_pip", check)
    update.run(Namespace(global_=True, PACKAGE=[], latest=latest))

    install_global.assert_called_once()
    expected = ["major", "tool[extra]"] if latest else ["tool[extra]"]
    assert sorted(install_global.call_args.args[0]) == expected
    assert install_global.call_args.kwargs == {"upgrade": True, "latest": latest}


def test_no_global_upgrades(tmp_path, monkeypatch):
    monkeypatch.setattr(venv, "GLOBAL_FOLDER", str(tmp_path))
    (tmp_path / "pinned==1.0").mkdir()
    check = Mock(return_value=['{"install": []}'])
    monkeypatch.setattr(pip_api, "execute_pip", check)
    install_global = Mock()
    monkeypatch.setattr(install, "install_global", install_global)

    update.run(Namespace(global_=True, PACKAGE=[], latest=True))

    install_global.assert_not_called()
    assert "pinned==1.0" in check.call_args.args[0]


@pytest.mark.parametrize("installed", ["1.0", "2.0"])
def test_reinstall_or_downgrade_is_not_an_upgrade(monkeypatch, installed):
    monkeypatch.setattr(pip_api, "get_pkg_info", lambda name: Namespace(version=installed))
    report = '{"install": [{"metadata": {"name": "tool", "version": "1.0"}}]}'
    monkeypatch.setattr(pip_api, "execute_pip", Mock(return_value=[report]))
    assert not pip_api.has_upgrade("tool", latest=True)


def test_explicit_global_update(monkeypatch):
    install_global = Mock()
    monkeypatch.setattr(install, "install_global", install_global)
    update.run(Namespace(global_=True, PACKAGE=["tool"], latest=True))
    install_global.assert_called_once_with(["tool"], upgrade=True, latest=True)


def test_upgrade_refreshes_cached_package_info(monkeypatch):
    monkeypatch.setattr(pip_api, "execute_pip", Mock(return_value=[]))
    monkeypatch.setattr(pip_api, "inspect_result", {"tool": object(), "other": object()})
    monkeypatch.setattr(pip_api, "get_active_venv", lambda: "tool")
    pip_api.install(["tool"], upgrade=True, latest=True)
    assert set(pip_api.inspect_result) == {"other"}
