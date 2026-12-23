"""Unit tests for scripts.update_readme.

Note:
    File   : test_update_readme.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from scripts.update_readme import HOSTS_END_MARK, HOSTS_START_MARK, get_hosts_head_str, get_time_str, update_readme


def test_get_time_str_and_hosts_head_str():
    """Test get_time_str format and get_hosts_head_str custom/default timestamp embedding."""
    auto_time = get_time_str()
    assert "UTC+08:00" in auto_time

    custom_time = "2026-12-23 20:00:00 UTC+08:00"
    head = get_hosts_head_str(custom_time)
    assert f"# Auto update time: {custom_time}" in head
    assert head.startswith("# GitHub IP hosts Start\n")

    default_head = get_hosts_head_str()
    assert "# Auto update time: " in default_head


def test_update_readme_replaces_section_and_validates_markers(tmp_path: Path, mocker: MockerFixture):
    """Test update_readme updates content between markers and raises ValueError if markers are missing."""
    readme_file = tmp_path / "README.md"
    readme_file.write_text(f"Header\n{HOSTS_START_MARK}\nold\n{HOSTS_END_MARK}\nFooter\n", encoding="utf-8")
    mocker.patch("scripts.update_readme.PROJECT_ROOT", tmp_path)

    update_readme("```\n140.82.112.4 github.com\n```")
    updated = readme_file.read_text(encoding="utf-8")
    assert "140.82.112.4 github.com" in updated
    assert "old" not in updated

    readme_file.write_text("No markers here\n", encoding="utf-8")
    with pytest.raises(ValueError, match="找不到"):
        update_readme("```\n140.82.112.4 github.com\n```")
