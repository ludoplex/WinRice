"""Tests for registry operations module."""

import pytest

from winrice.lib.registry import (
    KeyNotFoundError,
    RegistryError,
    _get_hive,
    get_dword,
    get_string,
    key_exists,
    value_exists,
)


class TestHiveMapping:
    """Tests for registry hive name mapping."""

    def test_hklm_mapping(self):
        """Test HKLM maps correctly."""
        import winreg

        assert _get_hive("HKLM") == winreg.HKEY_LOCAL_MACHINE
        assert _get_hive("HKEY_LOCAL_MACHINE") == winreg.HKEY_LOCAL_MACHINE

    def test_hkcu_mapping(self):
        """Test HKCU maps correctly."""
        import winreg

        assert _get_hive("HKCU") == winreg.HKEY_CURRENT_USER
        assert _get_hive("HKEY_CURRENT_USER") == winreg.HKEY_CURRENT_USER

    def test_case_insensitive(self):
        """Test hive names are case insensitive."""
        import winreg

        assert _get_hive("hklm") == winreg.HKEY_LOCAL_MACHINE
        assert _get_hive("Hkcu") == winreg.HKEY_CURRENT_USER

    def test_invalid_hive_raises(self):
        """Test invalid hive name raises ValueError."""
        with pytest.raises(ValueError, match="Unknown registry hive"):
            _get_hive("INVALID_HIVE")


class TestKeyExists:
    """Tests for key_exists function."""

    def test_existing_key(self):
        """Test detecting an existing registry key."""
        # SOFTWARE key always exists in HKLM
        assert key_exists("HKLM", r"SOFTWARE") is True

    def test_nonexistent_key(self):
        """Test detecting a nonexistent registry key."""
        assert key_exists("HKCU", r"Software\WinRice\NonExistent\Key") is False


class TestValueExists:
    """Tests for value_exists function."""

    def test_nonexistent_value(self):
        """Test detecting a nonexistent registry value."""
        result = value_exists("HKCU", r"Software\WinRice", "NonExistentValue")
        assert result is False


class TestGetDword:
    """Tests for get_dword function."""

    def test_nonexistent_returns_default(self):
        """Test nonexistent value returns default."""
        result = get_dword(
            "HKCU",
            r"Software\WinRice\NonExistent",
            "TestValue",
            default=42,
        )
        assert result == 42

    def test_default_is_zero(self):
        """Test default value is 0 when not specified."""
        result = get_dword(
            "HKCU",
            r"Software\WinRice\NonExistent",
            "TestValue",
        )
        assert result == 0


class TestGetString:
    """Tests for get_string function."""

    def test_nonexistent_returns_default(self):
        """Test nonexistent value returns default."""
        result = get_string(
            "HKCU",
            r"Software\WinRice\NonExistent",
            "TestValue",
            default="fallback",
        )
        assert result == "fallback"

    def test_default_is_empty_string(self):
        """Test default value is empty string when not specified."""
        result = get_string(
            "HKCU",
            r"Software\WinRice\NonExistent",
            "TestValue",
        )
        assert result == ""


class TestRegistryExceptions:
    """Tests for custom registry exceptions."""

    def test_registry_error_is_exception(self):
        """Test RegistryError is an Exception."""
        assert issubclass(RegistryError, Exception)

    def test_key_not_found_is_registry_error(self):
        """Test KeyNotFoundError is a RegistryError."""
        assert issubclass(KeyNotFoundError, RegistryError)
