"""Code Coverage Test.

Note:
    File   : test_functions.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from scripts.constants import DNS_API_CLOUDFLARE, DNS_API_GOOGLE, GITHUB_URLS
from scripts.get_ip import DNSRecord, URLIPMapping, validate_ip
from scripts.main import main
from scripts.update_readme import HOSTS_END_MARK, HOSTS_START_MARK, get_hosts_head_str


def test_dnsrecord_class():
    """Test DNSRecord class."""
    record = DNSRecord(name="example.com", type=1, TTL=300, data="1.2.3.4")
    assert record.name == "example.com"
    assert record.type == 1
    assert record.ttl == 300
    assert record.data == "1.2.3.4"


def test_urlipmapping_class():
    """Test URLIPMapping class."""
    mapping = URLIPMapping(url="example.com", ip="1.2.3.4")
    assert mapping.url == "example.com"
    assert mapping.ip == "1.2.3.4"
    assert mapping.to_dict() == {"example.com": "1.2.3.4"}
    assert str(mapping) == "URLIPMapping(url='example.com', ip='1.2.3.4')"


def test_constants():
    """Test constants."""
    assert isinstance(DNS_API_GOOGLE, str)
    assert isinstance(DNS_API_CLOUDFLARE, str)
    assert isinstance(GITHUB_URLS, list)
    assert all(isinstance(url, str) for url in GITHUB_URLS)


@pytest.mark.parametrize(
    "valid_ip",
    ["0.0.0.0", "1.2.3.4", "140.82.112.25", "255.255.255.255"],
)
def test_validate_ip_valid(valid_ip: str):
    """Test validate_ip accepts valid IPv4 addresses."""
    validate_ip(valid_ip)


@pytest.mark.parametrize(
    "invalid_ip",
    [
        "",
        "1.2.3",
        "1.2.3.4.5",
        "256.1.1.1",
        "-1.0.0.1",
        "01.02.03.04",
        "1.2.3.4/24",
        "::1",
        "abc.def.ghi.jkl",
    ],
)
def test_validate_ip_invalid(invalid_ip: str):
    """Test validate_ip rejects invalid IPv4 addresses."""
    with pytest.raises(ValueError, match="无效的 IP 地址"):
        validate_ip(invalid_ip)


def test_get_hosts_head_str():
    """Test get_hosts_head_str embeds the given or generated timestamp."""
    custom_time = "2026-12-23 20:00:00 UTC+08:00"
    head = get_hosts_head_str(custom_time)
    assert f"# Auto update time: {custom_time}" in head
    assert head.startswith("# GitHub IP hosts Start\n")


def test_main_uses_unified_timestamp(tmp_path: Path, mocker: MockerFixture):
    """Test main writes the exact same header timestamp to hosts, hosts_single, and README.md."""
    readme_file = tmp_path / "README.md"
    readme_file.write_text(f"# Title\n\n{HOSTS_START_MARK}\nold\n{HOSTS_END_MARK}\n", encoding="utf-8")

    mocker.patch("scripts.main.PROJECT_ROOT", tmp_path)
    mocker.patch("scripts.update_readme.PROJECT_ROOT", tmp_path)
    mocker.patch("sys.argv", ["github-ip-hosts", "--max_ips_per_url=2"])
    mocker.patch(
        "scripts.main.get_all_ips",
        return_value=[URLIPMapping("github.com", "140.82.112.4"), URLIPMapping("github.com", "140.82.113.4")],
    )
    mocker.patch(
        "scripts.main.sort_ips_by_latency",
        side_effect=lambda ips: ips,
    )
    spy_head = mocker.spy(__import__("scripts.main", fromlist=["get_hosts_head_str"]), "get_hosts_head_str")

    main()

    assert spy_head.call_count == 1
    hosts_text = (tmp_path / "hosts").read_text(encoding="utf-8")
    hosts_single_text = (tmp_path / "hosts_single").read_text(encoding="utf-8")
    readme_text = readme_file.read_text(encoding="utf-8")

    hosts_time_line = next(line for line in hosts_text.splitlines() if line.startswith("# Auto update time:"))
    single_time_line = next(line for line in hosts_single_text.splitlines() if line.startswith("# Auto update time:"))
    assert hosts_time_line == single_time_line
    assert hosts_time_line in readme_text
