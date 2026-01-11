"""UAC elevation utilities for WinRice.

Provides functions to check and request administrator privileges.
This module is designed to be reusable across projects.

Usage:
    from winrice.lib.elevation import is_admin, require_admin, run_as_admin

    if not is_admin():
        run_as_admin()  # Relaunch with elevation
        sys.exit(0)
"""

from __future__ import annotations

import ctypes
import logging
import sys
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

# Type variable for decorated functions
F = TypeVar("F", bound=Callable[..., Any])


def is_admin() -> bool:
    """Check if the current process has administrator privileges.

    Returns:
        True if running as administrator, False otherwise
    """
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except (AttributeError, OSError):
        # Not on Windows or API not available
        return False


def get_integrity_level() -> str:
    """Get the integrity level of the current process.

    Returns:
        Integrity level as string: "Untrusted", "Low", "Medium", "High", "System", or "Unknown"
    """
    try:
        # Import here to avoid issues on non-Windows
        import win32api
        import win32security

        token = win32security.OpenProcessToken(
            win32api.GetCurrentProcess(),
            win32security.TOKEN_QUERY,
        )

        sid, _ = win32security.GetTokenInformation(
            token,
            win32security.TokenIntegrityLevel,
        )

        integrity_levels = {
            0x0000: "Untrusted",
            0x1000: "Low",
            0x2000: "Medium",
            0x3000: "High",
            0x4000: "System",
        }

        # Get RID (last sub-authority) from SID
        rid = win32security.GetSidSubAuthority(
            sid,
            win32security.GetSidSubAuthorityCount(sid) - 1,
        )

        return integrity_levels.get(rid, f"Unknown ({rid:#x})")

    except ImportError:
        logger.warning("win32security not available, cannot determine integrity level")
        return "Unknown"
    except Exception as e:
        logger.warning(f"Failed to get integrity level: {e}")
        return "Unknown"


def run_as_admin(args: list[str] | None = None, wait: bool = False) -> bool:
    """Relaunch the current script with administrator privileges.

    Args:
        args: Command line arguments (defaults to sys.argv[1:])
        wait: Wait for the elevated process to complete

    Returns:
        True if elevation was requested successfully, False on error
    """
    if is_admin():
        logger.debug("Already running as administrator")
        return True

    try:
        import win32api
        import win32con
        import win32event
        import win32process
        from win32com.shell import shell, shellcon

        # Get the Python executable and script
        if getattr(sys, "frozen", False):
            # Running as compiled executable
            executable = sys.executable
            params = " ".join(args or sys.argv[1:])
        else:
            # Running as script
            executable = sys.executable
            script = sys.argv[0]
            params = f'"{script}" ' + " ".join(args or sys.argv[1:])

        logger.info(f"Requesting elevation: {executable} {params}")

        # Use ShellExecuteEx for elevation
        proc_info = shell.ShellExecuteEx(
            nShow=win32con.SW_SHOWNORMAL,
            fMask=shellcon.SEE_MASK_NOCLOSEPROCESS,
            lpVerb="runas",
            lpFile=executable,
            lpParameters=params,
        )

        if wait:
            # Wait for the process to complete
            handle = proc_info["hProcess"]
            win32event.WaitForSingleObject(handle, win32event.INFINITE)
            exit_code = win32process.GetExitCodeProcess(handle)
            win32api.CloseHandle(handle)
            logger.info(f"Elevated process exited with code: {exit_code}")

        return True

    except ImportError:
        logger.error("pywin32 not installed, cannot request elevation")
        return False
    except Exception as e:
        # User probably declined UAC
        logger.warning(f"Elevation request failed: {e}")
        return False


def require_admin(func: F) -> F:
    """Decorator to ensure a function runs with admin privileges.

    If not running as admin, raises PermissionError.

    Usage:
        @require_admin
        def modify_system_settings():
            ...
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not is_admin():
            raise PermissionError(f"Function '{func.__name__}' requires administrator privileges")
        return func(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


def ensure_admin_or_exit() -> None:
    """Ensure the script is running as admin, or relaunch with elevation.

    If elevation fails or is declined, exits the process.
    """
    if is_admin():
        return

    logger.info("Administrator privileges required, requesting elevation...")

    if run_as_admin(wait=False):
        # Elevated process started, exit current process
        sys.exit(0)
    else:
        logger.error("Failed to obtain administrator privileges")
        sys.exit(1)


def create_uac_manifest() -> str:
    """Generate a UAC manifest for requiring admin privileges.

    Returns:
        XML manifest content as string
    """
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <assemblyIdentity
    version="1.0.0.0"
    processorArchitecture="*"
    name="WinRice"
    type="win32"/>
  <description>Windows 11 Customization Tool</description>
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
    <security>
      <requestedPrivileges>
        <requestedExecutionLevel level="requireAdministrator" uiAccess="false"/>
      </requestedPrivileges>
    </security>
  </trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <!-- Windows 10 and 11 -->
      <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
    </application>
  </compatibility>
</assembly>
"""
