"""WinRice - Windows 11 Customization Tool.

Main entry point for the application.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Configure logging before imports
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False, log_file: Path | None = None) -> None:
    """Configure application logging.

    Args:
        verbose: Enable debug-level logging
        log_file: Optional path to log file
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
        root_logger.addHandler(file_handler)


def check_admin() -> bool:
    """Check if running with admin privileges and prompt if not."""
    from winrice.lib.elevation import is_admin

    if is_admin():
        return True

    logger.warning("Administrator privileges required for system modifications")
    return False


def run_gui() -> int:
    """Launch the GUI application.

    Returns:
        Exit code (0 for success)
    """
    try:
        from winrice.gui.main_window import WinRiceApp

        app = WinRiceApp()
        app.mainloop()
        return 0
    except ImportError as e:
        logger.error(f"Failed to import GUI components: {e}")
        logger.error("Make sure to run 'python generate.py' first to generate code")
        return 1
    except Exception as e:
        logger.exception(f"Application error: {e}")
        return 1


def run_cli(profile_path: Path) -> int:
    """Apply a profile from command line.

    Args:
        profile_path: Path to the profile INI file

    Returns:
        Exit code (0 for success)
    """
    from winrice.core.profile_manager import ProfileManager
    from winrice.system.settings import apply_all_settings, get_results_summary

    if not check_admin():
        logger.error("Must run as administrator to apply profiles")
        return 1

    try:
        manager = ProfileManager()
        profile = manager.load_profile(profile_path)
        logger.info(f"Applying profile: {profile.name}")

        # Convert profile to dict for apply_all_settings
        profile_dict = profile.to_ini_dict()
        results = apply_all_settings(profile_dict)

        success, failed = get_results_summary(results)
        logger.info(f"Applied {success} settings successfully, {failed} failed")

        return 0 if failed == 0 else 1
    except FileNotFoundError:
        logger.error(f"Profile not found: {profile_path}")
        return 1
    except Exception as e:
        logger.exception(f"Failed to apply profile: {e}")
        return 1


def list_profiles() -> int:
    """List all available profiles.

    Returns:
        Exit code (0 for success)
    """
    from winrice.core.profile_manager import ProfileManager

    manager = ProfileManager()
    profiles = manager.list_profiles()

    print("\nAvailable Profiles:")
    print("-" * 60)
    for name, path, is_builtin in profiles:
        source = "[built-in]" if is_builtin else "[user]"
        print(f"  {name:<30} {source:<12} {path}")
    print()

    return 0


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="WinRice - Windows 11 Customization Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  winrice                     Launch GUI
  winrice --list              List all profiles
  winrice --apply profile.ini Apply a profile from CLI
  winrice --verbose           Enable debug logging
        """,
    )

    parser.add_argument(
        "--apply",
        "-a",
        type=Path,
        metavar="PROFILE",
        help="Apply a profile from command line",
    )
    parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="List all available profiles",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose (debug) logging",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        metavar="FILE",
        help="Write logs to file",
    )
    parser.add_argument(
        "--no-admin-check",
        action="store_true",
        help="Skip administrator check (for testing)",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success)
    """
    args = parse_args()
    setup_logging(verbose=args.verbose, log_file=args.log_file)

    logger.info("WinRice starting...")

    # Handle CLI commands
    if args.list:
        return list_profiles()

    if args.apply:
        return run_cli(args.apply)

    # Default: launch GUI
    if not args.no_admin_check and not check_admin():
        # Could auto-elevate here, but let's just warn for now
        logger.warning("Running without admin - some features may not work")

    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
