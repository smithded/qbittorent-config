"""Tests du CLI : validation des arguments et choix du port."""

import configparser

import pytest

from qbt_optimizer import cli
from qbt_optimizer.settings import build_settings


def _config(**bittorrent):
    conf = configparser.RawConfigParser()
    conf.optionxform = str
    conf.add_section("BitTorrent")
    for key, value in bittorrent.items():
        conf.set("BitTorrent", key, value)
    return conf


@pytest.mark.parametrize("value", ["0", "-3", "nan", "inf", "abc"])
def test_upload_rejects_invalid(value):
    with pytest.raises(SystemExit):
        cli.parse_args(["--upload", value])


def test_upload_accepts_comma_decimal():
    assert cli.parse_args(["--upload", "1,5"]).upload == 1.5


@pytest.mark.parametrize("value", ["80", "70000", "x"])
def test_port_rejects_invalid(value):
    with pytest.raises(SystemExit):
        cli.parse_args(["--port", value])


def test_keeps_existing_port():
    args = cli.parse_args([])
    assert cli._choose_port(args, _config(**{"Session\\Port": "21867"})) == 21867


def test_explicit_port_wins():
    args = cli.parse_args(["--port", "51413"])
    assert cli._choose_port(args, _config(**{"Session\\Port": "21867"})) == 51413


@pytest.mark.parametrize("existing", [None, "6881", "80"])
def test_new_port_when_missing_default_or_invalid(existing):
    conf = _config(**({"Session\\Port": existing} if existing else {}))
    port = cli._choose_port(cli.parse_args([]), conf)
    assert 49152 <= port <= 65535


def test_new_port_flag_forces_change():
    conf = _config(**{"Session\\Port": "21867"})
    assert cli._choose_port(cli.parse_args(["--new-port"]), conf) != 21867


def test_settings_are_single_line_strings():
    settings = build_settings(915, 50000, "udp://a\\nudp://b", 8)
    for values in settings.values():
        for value in values.values():
            assert isinstance(value, str)
            assert "\n" not in value
