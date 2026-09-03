from __future__ import annotations

from tests.test_cli_entrypoint import run_cli


def test_every_first_server_command_has_offline_help() -> None:
    paths = [
        ("health",),
        ("version",),
        ("instrument", "list"),
        ("instrument", "search"),
        ("instrument", "resolve"),
        ("instrument", "show"),
        ("local-data", "list"),
        ("stock", "quotes"),
        ("stock", "bars"),
        ("index", "quotes"),
        ("index", "bars"),
        ("index", "constituents"),
        ("crypto", "quotes"),
        ("crypto", "bars"),
        ("futures", "quotes"),
        ("futures", "bars"),
    ]

    for path in paths:
        result = run_cli(*path, "--help")
        assert result.returncode == 0, (path, result.stderr)
        assert result.stderr == ""
        assert "Options:" in result.stdout


def test_stock_bars_help_documents_forward_adjustment_default() -> None:
    result = run_cli("stock", "bars", "--help")

    assert result.returncode == 0
    assert "--adjustment [none|forward|backward]" in result.stdout
    assert "[default: forward]" in result.stdout
