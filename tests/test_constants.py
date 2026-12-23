"""Unit tests for scripts.constants.

Note:
    File   : test_constants.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

from pathlib import Path

from scripts.constants import DNS_API_CLOUDFLARE, DNS_API_GOOGLE, GITHUB_URLS, MIN_SUCCESS_RATE, PROJECT_ROOT


def test_constants_types_and_values():
    """Test constant types, URL list uniqueness, and threshold range."""
    assert isinstance(PROJECT_ROOT, Path)
    assert PROJECT_ROOT.is_dir()
    assert isinstance(DNS_API_GOOGLE, str)
    assert isinstance(DNS_API_CLOUDFLARE, str)
    assert 0.0 < MIN_SUCCESS_RATE <= 1.0
    assert isinstance(GITHUB_URLS, list)
    assert len(GITHUB_URLS) > 0
    assert all(isinstance(url, str) and url for url in GITHUB_URLS)
    assert len(GITHUB_URLS) == len(set(GITHUB_URLS))
