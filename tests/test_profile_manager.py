"""Tests for ProfileManager."""

from pathlib import Path

import pytest

from winrice.core.models import Profile
from winrice.core.profile_manager import ProfileManager


@pytest.fixture
def temp_profiles_dir(tmp_path):
    """Create a temporary profiles directory."""
    profiles_dir = tmp_path / "profiles"
    profiles_dir.mkdir()
    return profiles_dir


@pytest.fixture
def temp_user_dir(tmp_path):
    """Create a temporary user profiles directory."""
    user_dir = tmp_path / "user_profiles"
    user_dir.mkdir()
    return user_dir


@pytest.fixture
def profile_manager(temp_profiles_dir, temp_user_dir):
    """Create a ProfileManager with temporary directories."""
    return ProfileManager(
        profiles_dir=temp_profiles_dir,
        user_dir=temp_user_dir,
    )


class TestProfileManager:
    """Tests for ProfileManager class."""

    def test_list_profiles_empty(self, profile_manager):
        """Test listing profiles when directories are empty."""
        profiles = profile_manager.list_profiles()
        assert profiles == []

    def test_save_and_load_profile(self, profile_manager):
        """Test saving and loading a profile."""
        original = Profile(
            name="Test Profile",
            description="A test profile",
        )
        original.gaming.game_mode = False

        # Save
        saved_path = profile_manager.save_profile(original)
        assert saved_path.exists()

        # Load
        loaded = profile_manager.load_profile(saved_path)
        assert loaded.name == original.name
        assert loaded.description == original.description
        assert loaded.gaming.game_mode == original.gaming.game_mode

    def test_list_profiles_after_save(self, profile_manager):
        """Test list_profiles finds saved profiles."""
        profile = Profile(name="Listed Profile")
        profile_manager.save_profile(profile)

        profiles = profile_manager.list_profiles()
        assert len(profiles) == 1
        name, path, is_builtin = profiles[0]
        assert "Listed Profile" in name
        assert not is_builtin  # User profile

    def test_builtin_vs_user_profiles(self, profile_manager, temp_profiles_dir):
        """Test distinction between built-in and user profiles."""
        # Create a built-in profile
        builtin_path = temp_profiles_dir / "01_builtin.ini"
        builtin_path.write_text("[profile]\nname = Built-in\n")

        # Create a user profile
        user_profile = Profile(name="User Profile")
        profile_manager.save_profile(user_profile)

        profiles = profile_manager.list_profiles()
        assert len(profiles) == 2

        # Check built-in flag
        for name, _path, is_builtin in profiles:
            if "Built-in" in name or "Builtin" in name:
                assert is_builtin
            else:
                assert not is_builtin

    def test_delete_user_profile(self, profile_manager):
        """Test deleting a user profile."""
        profile = Profile(name="To Delete")
        saved_path = profile_manager.save_profile(profile)

        assert saved_path.exists()
        result = profile_manager.delete_profile(saved_path)
        assert result is True
        assert not saved_path.exists()

    def test_delete_nonexistent_profile(self, profile_manager, tmp_path):
        """Test deleting a profile that doesn't exist."""
        fake_path = tmp_path / "nonexistent.ini"
        result = profile_manager.delete_profile(fake_path)
        assert result is False

    def test_duplicate_profile(self, profile_manager):
        """Test duplicating a profile."""
        original = Profile(name="Original", description="Original profile")
        original.power.hibernate_enabled = True
        original_path = profile_manager.save_profile(original)

        # Duplicate
        new_path = profile_manager.duplicate_profile(original_path, "Duplicated")
        assert new_path.exists()

        # Load and verify
        duplicated = profile_manager.load_profile(new_path)
        assert duplicated.name == "Duplicated"
        assert duplicated.power.hibernate_enabled is True

    def test_load_nonexistent_profile(self, profile_manager, tmp_path):
        """Test loading a profile that doesn't exist."""
        fake_path = tmp_path / "nonexistent.ini"
        with pytest.raises(FileNotFoundError):
            profile_manager.load_profile(fake_path)

    def test_path_to_name_conversion(self):
        """Test path to display name conversion."""
        # With numeric prefix
        assert ProfileManager._path_to_name(Path("01_lan_gaming.ini")) == "Lan Gaming"
        # Without prefix
        assert ProfileManager._path_to_name(Path("creative.ini")) == "Creative"
        # With underscores
        assert ProfileManager._path_to_name(Path("dev_workstation.ini")) == "Dev Workstation"

    def test_name_to_filename_conversion(self):
        """Test display name to filename conversion."""
        assert ProfileManager._name_to_filename("LAN Gaming") == "lan_gaming"
        assert ProfileManager._name_to_filename("Dev Workstation") == "dev_workstation"
        assert ProfileManager._name_to_filename("Test!@#$") == "test"


class TestProfileManagerWithRealProfiles:
    """Tests using the actual profiles directory."""

    def test_list_builtin_profiles(self):
        """Test that built-in profiles can be listed."""
        manager = ProfileManager()
        profiles = manager.list_profiles()

        # Should have at least the 11 default profiles
        assert len(profiles) >= 11

        # All should be marked as built-in
        builtin_count = sum(1 for _, _, is_builtin in profiles if is_builtin)
        assert builtin_count >= 11

    def test_load_each_builtin_profile(self):
        """Test that each built-in profile can be loaded."""
        manager = ProfileManager()
        profiles = manager.list_profiles()

        for _name, path, is_builtin in profiles:
            if is_builtin:
                profile = manager.load_profile(path)
                assert profile.name
                assert isinstance(profile.power.hibernate_enabled, bool)
                assert isinstance(profile.gaming.game_mode, bool)
