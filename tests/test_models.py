"""Tests for Pydantic models."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from winrice.core.models import (
    GamingSettings,
    Powerplan,
    PowerSettings,
    PrivacySettings,
    Profile,
    Telemetry,
)


class TestPowerSettings:
    """Tests for PowerSettings model."""

    def test_default_values(self):
        """Test default values are set correctly."""
        settings = PowerSettings()
        assert settings.power_plan == Powerplan.HIGH_PERFORMANCE
        assert settings.hibernate_enabled is False
        assert settings.sleep_timeout_ac == 0
        assert settings.monitor_timeout_ac == 15
        assert settings.usb_selective_suspend is False

    def test_custom_values(self):
        """Test custom values are accepted."""
        settings = PowerSettings(
            power_plan=Powerplan.BALANCED,
            hibernate_enabled=True,
            sleep_timeout_ac=30,
        )
        assert settings.power_plan == Powerplan.BALANCED
        assert settings.hibernate_enabled is True
        assert settings.sleep_timeout_ac == 30

    @given(st.integers(0, 3600))
    def test_sleep_timeout_range(self, timeout):
        """Test sleep timeout accepts valid range."""
        settings = PowerSettings(sleep_timeout_ac=timeout)
        assert settings.sleep_timeout_ac == timeout

    def test_sleep_timeout_min_boundary(self):
        """Test sleep timeout rejects values below minimum."""
        with pytest.raises(ValueError):
            PowerSettings(sleep_timeout_ac=-1)

    def test_sleep_timeout_max_boundary(self):
        """Test sleep timeout rejects values above maximum."""
        with pytest.raises(ValueError):
            PowerSettings(sleep_timeout_ac=3601)


class TestPrivacySettings:
    """Tests for PrivacySettings model."""

    def test_default_values(self):
        """Test default values are set correctly."""
        settings = PrivacySettings()
        assert settings.telemetry == Telemetry.SECURITY
        assert settings.advertising_id is False
        assert settings.activity_history is False
        assert settings.location_services is False

    def test_telemetry_enum_values(self):
        """Test all telemetry enum values are valid."""
        for level in ["full", "basic", "security"]:
            settings = PrivacySettings(telemetry=level)
            assert settings.telemetry.value == level


class TestGamingSettings:
    """Tests for GamingSettings model."""

    def test_default_values(self):
        """Test default values favor gaming performance."""
        settings = GamingSettings()
        assert settings.game_mode is True
        assert settings.game_bar is False
        assert settings.game_dvr is False
        assert settings.hags is True
        assert settings.mouse_acceleration is False


class TestProfile:
    """Tests for Profile model."""

    def test_profile_creation(self):
        """Test profile can be created with name."""
        profile = Profile(name="Test Profile")
        assert profile.name == "Test Profile"
        assert profile.description == ""

    def test_profile_with_description(self):
        """Test profile accepts description."""
        profile = Profile(name="Test", description="A test profile")
        assert profile.description == "A test profile"

    def test_profile_has_all_categories(self):
        """Test profile includes all settings categories."""
        profile = Profile(name="Test")
        assert hasattr(profile, "power")
        assert hasattr(profile, "privacy")
        assert hasattr(profile, "gaming")
        assert hasattr(profile, "services")
        assert hasattr(profile, "network")
        assert hasattr(profile, "explorer")

    def test_profile_serialization_roundtrip(self):
        """Test profile can be serialized and deserialized."""
        original = Profile(
            name="Roundtrip Test",
            description="Testing serialization",
        )
        original.power.hibernate_enabled = True
        original.gaming.game_mode = False

        ini_dict = original.to_ini_dict()
        restored = Profile.from_ini_dict(ini_dict)

        assert restored.name == original.name
        assert restored.description == original.description
        assert restored.power.hibernate_enabled == original.power.hibernate_enabled
        assert restored.gaming.game_mode == original.gaming.game_mode

    @given(st.text(min_size=1, max_size=100))
    def test_profile_name_property(self, name):
        """Test profile accepts various name strings."""
        profile = Profile(name=name)
        assert profile.name == name

    def test_profile_empty_name_rejected(self):
        """Test profile rejects empty name."""
        with pytest.raises(ValueError):
            Profile(name="")

    def test_to_ini_dict_structure(self):
        """Test INI dict has correct structure."""
        profile = Profile(name="Test")
        ini_dict = profile.to_ini_dict()

        assert "profile" in ini_dict
        assert "power" in ini_dict
        assert "privacy" in ini_dict
        assert "gaming" in ini_dict
        assert ini_dict["profile"]["name"] == "Test"

    def test_from_ini_dict_with_missing_sections(self):
        """Test profile handles missing INI sections gracefully."""
        minimal_data = {
            "profile": {"name": "Minimal"},
        }
        profile = Profile.from_ini_dict(minimal_data)
        assert profile.name == "Minimal"
        # Should use defaults for missing sections
        assert profile.power.power_plan == Powerplan.HIGH_PERFORMANCE
