"""Unit tests for scripts.process_ip.

Note:
    File   : test_process_ip.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

import logging
import ssl
from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from scripts.constants import MIN_SUCCESS_RATE
from scripts.get_ip import URLIPMapping
from scripts.process_ip import (
    check_min_resolution_rate,
    create_ssl_context,
    format_host_strings,
    merge_deduplicate_ips,
    select_first_ip,
    select_limited_ips,
    sort_ips_by_latency,
    tls_latency,
)


def test_create_ssl_context():
    """Test create_ssl_context enables hostname check and required certificate verification."""
    ctx = create_ssl_context()
    assert ctx.check_hostname is True
    assert ctx.verify_mode == ssl.CERT_REQUIRED


def test_tls_latency_success_and_sni(mocker: MockerFixture):
    """Test tls_latency passes SNI server_hostname and returns minimum handshake time."""
    mock_sock = MagicMock()
    mock_sock.__enter__.return_value = mock_sock
    mock_conn = mocker.patch("scripts.process_ip.socket.create_connection", return_value=mock_sock)

    mock_ssl_sock = MagicMock()
    mock_ssl_sock.__enter__.return_value = mock_ssl_sock
    mock_ctx = MagicMock(spec=ssl.SSLContext)
    mock_ctx.wrap_socket.return_value = mock_ssl_sock

    mocker.patch(
        "scripts.process_ip.time.perf_counter",
        side_effect=[1.00, 1.05, 2.00, 2.02, 3.00, 3.04],
    )

    latency = tls_latency("140.82.112.4", "github.com.", attempts=3, ssl_context=mock_ctx)

    assert latency == pytest.approx(0.02)
    assert mock_conn.call_count == 3
    mock_ctx.wrap_socket.assert_called_with(mock_sock, server_hostname="github.com")


def test_tls_latency_cert_verification_error_fails_fast(mocker: MockerFixture):
    """Test tls_latency aborts immediately without retrying when SNI/certificate verification fails."""
    mock_sock = MagicMock()
    mock_sock.__enter__.return_value = mock_sock
    mock_conn = mocker.patch("scripts.process_ip.socket.create_connection", return_value=mock_sock)

    mock_ctx = MagicMock(spec=ssl.SSLContext)
    mock_ctx.wrap_socket.side_effect = ssl.SSLCertVerificationError("hostname mismatch")

    latency = tls_latency("1.2.3.4", "github.com", attempts=3, ssl_context=mock_ctx)

    assert latency is None
    assert mock_conn.call_count == 1


def test_tls_latency_retries_on_os_error_and_handles_invalid_hostname(mocker: MockerFixture):
    """Test tls_latency retries on transient OSError and rejects empty/dot hostnames."""
    assert tls_latency("140.82.112.4", "   ") is None
    assert tls_latency("140.82.112.4", ".invalid") is None

    mock_conn = mocker.patch("scripts.process_ip.socket.create_connection", side_effect=TimeoutError("timed out"))
    mock_ctx = MagicMock(spec=ssl.SSLContext)

    assert tls_latency("140.82.112.4", "github.com", attempts=3, ssl_context=mock_ctx) is None
    assert mock_conn.call_count == 3


def test_sort_ips_by_latency_filters_invalid_and_unreachable_ips(mocker: MockerFixture):
    """Test sort_ips_by_latency drops cert-mismatched, unreachable, and placeholder entries."""
    records = [
        URLIPMapping("github.com", "1.1.1.1"),
        URLIPMapping("github.com", "140.82.113.4"),
        URLIPMapping("github.com", "140.82.112.4"),
        URLIPMapping("github.com", "# "),
        URLIPMapping("dead.github.com", "2.2.2.2"),
    ]

    mock_ctx = MagicMock(spec=ssl.SSLContext)
    mocker.patch("scripts.process_ip.create_ssl_context", return_value=mock_ctx)
    mock_tls = mocker.patch(
        "scripts.process_ip.tls_latency",
        side_effect=lambda ip, server_hostname, ssl_context=None: {
            "1.1.1.1": None,
            "140.82.113.4": 0.08,
            "140.82.112.4": 0.03,
            "2.2.2.2": None,
        }[ip],
    )

    sorted_tls = sort_ips_by_latency(records)
    assert sorted_tls == [
        URLIPMapping("github.com", "140.82.112.4"),
        URLIPMapping("github.com", "140.82.113.4"),
    ]
    assert mock_tls.call_count == 4


def test_check_min_resolution_rate(caplog: pytest.LogCaptureFixture):
    """Test check_min_resolution_rate boundary at 80% and empty targets handling."""
    targets = ["d1.com", "d2.com", "d3.com", "d4.com", "d5.com"]
    four_resolved = [
        URLIPMapping("d1.com", "1.1.1.1"),
        URLIPMapping("d1.com", "1.1.1.2"),
        URLIPMapping("d2.com", "1.1.1.3"),
        URLIPMapping("d3.com", "1.1.1.4"),
        URLIPMapping("d4.com", "1.1.1.5"),
    ]
    assert check_min_resolution_rate(four_resolved, targets, min_rate=MIN_SUCCESS_RATE) is True

    three_resolved = [r for r in four_resolved if r.url != "d4.com"]
    with caplog.at_level(logging.ERROR):
        assert check_min_resolution_rate(three_resolved, targets, min_rate=MIN_SUCCESS_RATE) is False
    assert any("d4.com, d5.com" in rec.message for rec in caplog.records)

    assert check_min_resolution_rate(four_resolved, []) is False


def test_selection_merge_and_formatting_helpers():
    """Test merge_deduplicate_ips, select_first_ip, select_limited_ips, and format_host_strings."""
    ips1 = [URLIPMapping("b.com", "1.1.1.2"), URLIPMapping("a.com", "10.0.0.1")]
    ips2 = [
        URLIPMapping("a.com", "10.0.0.1"),
        URLIPMapping("a.com", "10.0.0.2"),
        URLIPMapping("a.com", "10.0.0.3"),
    ]

    merged = merge_deduplicate_ips(ips1, ips2)
    assert merged == [
        URLIPMapping("a.com", "10.0.0.1"),
        URLIPMapping("a.com", "10.0.0.2"),
        URLIPMapping("a.com", "10.0.0.3"),
        URLIPMapping("b.com", "1.1.1.2"),
    ]

    assert select_first_ip(merged) == [
        URLIPMapping("a.com", "10.0.0.1"),
        URLIPMapping("b.com", "1.1.1.2"),
    ]

    limited = select_limited_ips(merged, max_ips_per_url=2)
    assert limited == [
        URLIPMapping("a.com", "10.0.0.1"),
        URLIPMapping("a.com", "10.0.0.2"),
        URLIPMapping("b.com", "1.1.1.2"),
    ]

    formatted = format_host_strings(limited)
    assert formatted == "10.0.0.1 a.com\n10.0.0.2 a.com\n1.1.1.2  b.com"
