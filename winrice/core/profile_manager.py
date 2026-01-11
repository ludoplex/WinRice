"""Profile management for WinRice.

Handles loading, saving, and managing configuration profiles.
Profiles are stored as INI files for human readability and easy editing.
"""

from __future__ import annotations

import configparser
import logging
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from winrice.core.models import Profile

logger = logging.getLogger(__name__)

# Default locations
DEFAULT_PROFILES_DIR = Path(__file__).parent.parent.parent / "profiles"
USER_PROFILES_DIR = Path.home() / ".winrice" / "profiles"


class ProfileManager:
    """Manages loading and saving of configuration profiles."""

    def __init__(
        self,
        profiles_dir: Path | None = None,
        user_dir: Path | None = None,
    ):
        """Initialize profile manager.

        Args:
            profiles_dir: Directory containing built-in profiles
            user_dir: Directory for user-created profiles
        """
        self.profiles_dir = profiles_dir or DEFAULT_PROFILES_DIR
        self.user_dir = user_dir or USER_PROFILES_DIR

        # Ensure directories exist
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self.user_dir.mkdir(parents=True, exist_ok=True)

    def list_profiles(self) -> list[tuple[str, Path, bool]]:
        """List all available profiles.

        Returns:
            List of (name, path, is_builtin) tuples
        """
        profiles = []

        # Built-in profiles
        for path in sorted(self.profiles_dir.glob("*.ini")):
            name = self._path_to_name(path)
            profiles.append((name, path, True))

        # User profiles
        for path in sorted(self.user_dir.glob("*.ini")):
            name = self._path_to_name(path)
            # Skip if there's a built-in with same name
            if not any(p[0] == name for p in profiles):
                profiles.append((name, path, False))

        return profiles

    def load_profile(self, path: Path) -> Profile:
        """Load a profile from an INI file.

        Args:
            path: Path to the INI file

        Returns:
            Profile object

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file is invalid
        """
        from winrice.core.models import Profile

        if not path.exists():
            raise FileNotFoundError(f"Profile not found: {path}")

        config = configparser.ConfigParser()
        config.read(path, encoding="utf-8")

        # Convert ConfigParser to dict
        data: dict[str, dict[str, str]] = {}
        for section in config.sections():
            data[section] = dict(config[section])

        return Profile.from_ini_dict(data)

    def save_profile(self, profile: Profile, path: Path | None = None) -> Path:
        """Save a profile to an INI file.

        Args:
            profile: Profile object to save
            path: Optional path (defaults to user_dir/name.ini)

        Returns:
            Path where the profile was saved
        """
        if path is None:
            safe_name = self._name_to_filename(profile.name)
            path = self.user_dir / f"{safe_name}.ini"

        config = configparser.ConfigParser()

        # Convert profile to dict and write sections
        data = profile.to_ini_dict()
        for section, values in data.items():
            config[section] = values

        # Write with comments
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# WinRice Profile: {profile.name}\n")
            f.write(f"# {profile.description}\n\n")
            config.write(f)

        logger.info(f"Saved profile to: {path}")
        return path

    def delete_profile(self, path: Path) -> bool:
        """Delete a user profile.

        Args:
            path: Path to the profile file

        Returns:
            True if deleted, False if file is built-in or doesn't exist
        """
        # Don't allow deleting built-in profiles
        if self.profiles_dir in path.parents or path.parent == self.profiles_dir:
            logger.warning(f"Cannot delete built-in profile: {path}")
            return False

        if path.exists():
            path.unlink()
            logger.info(f"Deleted profile: {path}")
            return True

        return False

    def duplicate_profile(
        self,
        source_path: Path,
        new_name: str,
    ) -> Path:
        """Duplicate a profile with a new name.

        Args:
            source_path: Path to source profile
            new_name: Name for the new profile

        Returns:
            Path to the new profile
        """
        profile = self.load_profile(source_path)
        profile.name = new_name
        return self.save_profile(profile)

    def import_profile(self, source_path: Path) -> Path:
        """Import a profile from an external location.

        Args:
            source_path: Path to the profile to import

        Returns:
            Path to the imported profile in user_dir
        """
        profile = self.load_profile(source_path)
        return self.save_profile(profile)

    def export_profile(self, profile_path: Path, dest_path: Path) -> Path:
        """Export a profile to an external location.

        Args:
            profile_path: Path to the profile to export
            dest_path: Destination path

        Returns:
            Path where the profile was exported
        """
        shutil.copy2(profile_path, dest_path)
        logger.info(f"Exported profile to: {dest_path}")
        return dest_path

    def sync_from_network(self, network_path: Path) -> int:
        """Sync profiles from a network location.

        Args:
            network_path: UNC path or network drive path

        Returns:
            Number of profiles synced
        """
        if not network_path.exists():
            logger.warning(f"Network path not accessible: {network_path}")
            return 0

        count = 0
        for source in network_path.glob("*.ini"):
            dest = self.user_dir / source.name
            if not dest.exists() or source.stat().st_mtime > dest.stat().st_mtime:
                shutil.copy2(source, dest)
                count += 1
                logger.info(f"Synced: {source.name}")

        return count

    @staticmethod
    def _path_to_name(path: Path) -> str:
        """Convert a path to a display name."""
        name = path.stem
        # Remove numeric prefix if present (e.g., "01_lan_gaming" -> "lan_gaming")
        if name[:2].isdigit() and name[2] == "_":
            name = name[3:]
        # Convert underscores to spaces and title case
        return name.replace("_", " ").title()

    @staticmethod
    def _name_to_filename(name: str) -> str:
        """Convert a display name to a safe filename."""
        # Lowercase, replace spaces with underscores
        safe = name.lower().replace(" ", "_")
        # Remove any characters that aren't alphanumeric or underscore
        safe = "".join(c for c in safe if c.isalnum() or c == "_")
        return safe


def get_default_manager() -> ProfileManager:
    """Get a ProfileManager with default paths."""
    return ProfileManager()
