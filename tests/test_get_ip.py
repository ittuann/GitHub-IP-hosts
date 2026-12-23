"""Unit tests for scripts.get_ip.

Note:
    File   : test_get_ip.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

from unittest.mock import MagicMock

import pytest
import requests  # type: ignore
from pytest_mock import MockerFixture

from scripts.get_ip import (
    DNSRecord,
    URLIPMapping,
    fetch_dns_records,
    get_all_ips,
    validate_ip,
    validate_str_url,
)


def test_dnsrecord_class():
    """Test DNSRecord class."""
    record = DNSRecord(name="example.com", type=1, TTL=300, data="1.2.3.4")
    assert record.name == "example.com"
    assert record.type == 1
    assert record.ttl == 300
    assert record.data == "1.2.3.4"


def test_urlipmapping_class():
    """Test URLIPMapping class and type validation."""
    mapping = URLIPMapping(url="example.com", ip="1.2.3.4")
    assert mapping.url == "example.com"
    assert mapping.ip == "1.2.3.4"
    assert mapping.to_dict() == {"example.com": "1.2.3.4"}
    assert str(mapping) == "URLIPMapping(url='example.com', ip='1.2.3.4')"

    with pytest.raises(TypeError):
        URLIPMapping(url=123, ip="1.2.3.4")  # type: ignore[arg-type]


def test_validate_str_url():
    """Test validate_str_url accepts bare hostnames and full URLs, rejecting invalid URLs."""
    validate_str_url("github.com")
    validate_str_url("https://dns.google/resolve")

    with pytest.raises(ValueError, match="无效的 URL"):
        validate_str_url("http://")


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


def test_fetch_dns_records_filters_non_a_and_invalid_ips(mocker: MockerFixture):
    """Test fetch_dns_records keeps only valid type-1 IPv4 records."""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "Answer": [
            {"name": "github.com", "type": 5, "TTL": 60, "data": "cname.github.com"},
            {"name": "github.com", "type": 1, "TTL": 60, "data": "140.82.112.4"},
            {"name": "github.com", "type": 1, "TTL": 60, "data": "999.999.999.999"},
        ]
    }
    mocker.patch("scripts.get_ip.requests.get", return_value=mock_resp)

    records = fetch_dns_records("https://dns.google/resolve", "github.com")
    assert len(records) == 1
    assert records[0].data == "140.82.112.4"


def test_fetch_dns_records_retries_and_raises(mocker: MockerFixture):
    """Test fetch_dns_records retries on network errors and raises RuntimeError after exhausting retries."""
    mocker.patch("scripts.get_ip.time.sleep")
    mock_get = mocker.patch("scripts.get_ip.requests.get", side_effect=requests.Timeout("timeout"))

    with pytest.raises(RuntimeError, match="在 2 次尝试后无法完成请求"):
        fetch_dns_records("https://dns.google/resolve", "github.com", retries_num=2)
    assert mock_get.call_count == 2


def test_get_all_ips_skips_failed_domains(mocker: MockerFixture):
    """Test get_all_ips returns valid mappings and omits domains without A records."""
    mocker.patch(
        "scripts.get_ip.fetch_dns_records",
        side_effect=[
            [DNSRecord(name="github.com", type=1, TTL=60, data="140.82.112.4")],
            [],
        ],
    )

    results = get_all_ips(["github.com", "fail.github.com"], "https://dns.google/resolve")
    assert results == [URLIPMapping("github.com", "140.82.112.4")]
