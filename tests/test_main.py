"""Unit tests for scripts.main.

Note:
    File   : test_main.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

import logging
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from scripts.get_ip import URLIPMapping
from scripts.main import main
from scripts.update_readme import HOSTS_END_MARK, HOSTS_START_MARK


def test_main_uses_unified_timestamp(tmp_path: Path, mocker: MockerFixture):
    """Test main writes the exact same header timestamp to hosts, hosts_single, and README.md."""
    readme_file = tmp_path / "README.md"
    readme_file.write_text(f"# Title\n\n{HOSTS_START_MARK}\nold\n{HOSTS_END_MARK}\n", encoding="utf-8")

    mocker.patch("scripts.main.PROJECT_ROOT", tmp_path)
    mocker.patch("scripts.update_readme.PROJECT_ROOT", tmp_path)
    mocker.patch("scripts.main.GITHUB_URLS", ["github.com"])
    mocker.patch("sys.argv", ["github-ip-hosts", "--max_ips_per_url=2"])
    mocker.patch(
        "scripts.main.get_all_ips",
        return_value=[URLIPMapping("github.com", "140.82.112.4"), URLIPMapping("github.com", "140.82.113.4")],
    )
    mock_sort = mocker.patch(
        "scripts.main.sort_ips_by_latency",
        side_effect=lambda ips: ips,
    )
    spy_head = mocker.spy(__import__("scripts.main", fromlist=["get_hosts_head_str"]), "get_hosts_head_str")

    main()

    mock_sort.assert_called_once()
    assert spy_head.call_count == 1
    hosts_text = (tmp_path / "hosts").read_text(encoding="utf-8")
    hosts_single_text = (tmp_path / "hosts_single").read_text(encoding="utf-8")
    readme_text = readme_file.read_text(encoding="utf-8")

    hosts_time_line = next(line for line in hosts_text.splitlines() if line.startswith("# Auto update time:"))
    single_time_line = next(line for line in hosts_single_text.splitlines() if line.startswith("# Auto update time:"))
    assert hosts_time_line == single_time_line
    assert hosts_time_line in readme_text


def test_main_rejects_no_verify_tls_option(mocker: MockerFixture):
    """Test CLI does not allow bypassing TLS verification via --no-verify-tls."""
    mocker.patch("sys.argv", ["github-ip-hosts", "--no-verify-tls"])
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 2


def test_main_aborts_when_resolution_rate_below_threshold(
    tmp_path: Path, mocker: MockerFixture, caplog: pytest.LogCaptureFixture
):
    """Test main logs an error, exits with code 1, and does not touch files when resolution rate < 80%."""
    readme_file = tmp_path / "README.md"
    initial_readme = f"# Title\n\n{HOSTS_START_MARK}\nkeep_old\n{HOSTS_END_MARK}\n"
    readme_file.write_text(initial_readme, encoding="utf-8")

    target_urls = ["a.github.com", "b.github.com", "c.github.com", "d.github.com", "e.github.com"]
    mocker.patch("scripts.main.PROJECT_ROOT", tmp_path)
    mocker.patch("scripts.update_readme.PROJECT_ROOT", tmp_path)
    mocker.patch("scripts.main.GITHUB_URLS", target_urls)
    mocker.patch("sys.argv", ["github-ip-hosts"])
    valid_records = [
        URLIPMapping("a.github.com", "140.82.112.1"),
        URLIPMapping("b.github.com", "140.82.112.2"),
        URLIPMapping("c.github.com", "140.82.112.3"),
    ]
    mocker.patch("scripts.main.get_all_ips", return_value=valid_records)
    mocker.patch("scripts.main.sort_ips_by_latency", return_value=valid_records)

    with caplog.at_level(logging.ERROR), pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    assert any("有效域名解析率过低" in record.message for record in caplog.records)
    assert not (tmp_path / "hosts").exists()
    assert not (tmp_path / "hosts_single").exists()
    assert readme_file.read_text(encoding="utf-8") == initial_readme
