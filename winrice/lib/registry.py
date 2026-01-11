"""Registry operations library for WinRice.

Provides safe, typed access to Windows Registry with proper error handling.
This module is designed to be reusable across projects.

Usage:
    from winrice.lib.registry import get_dword, set_dword, get_string, set_string

    # Read a DWORD value
    value = get_dword("HKCU", r"Software\\Microsoft\\GameBar", "AutoGameModeEnabled", default=0)

    # Write a DWORD value
    success = set_dword("HKCU", r"Software\\Microsoft\\GameBar", "AutoGameModeEnabled", 1)
"""

from __future__ import annotations

import logging
import winreg
from collections.abc import Generator
from contextlib import contextmanager
from typing import Literal

logger = logging.getLogger(__name__)

# Type alias for registry hive names
HiveName = Literal["HKLM", "HKCU", "HKCR", "HKU", "HKCC"]

# Map string hive names to winreg constants
HIVES: dict[str, int] = {
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
    "HKCU": winreg.HKEY_CURRENT_USER,
    "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
    "HKCR": winreg.HKEY_CLASSES_ROOT,
    "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT,
    "HKU": winreg.HKEY_USERS,
    "HKEY_USERS": winreg.HKEY_USERS,
    "HKCC": winreg.HKEY_CURRENT_CONFIG,
    "HKEY_CURRENT_CONFIG": winreg.HKEY_CURRENT_CONFIG,
}

# Registry value types
REG_TYPES: dict[str, int] = {
    "REG_SZ": winreg.REG_SZ,
    "REG_EXPAND_SZ": winreg.REG_EXPAND_SZ,
    "REG_BINARY": winreg.REG_BINARY,
    "REG_DWORD": winreg.REG_DWORD,
    "REG_QWORD": winreg.REG_QWORD,
    "REG_MULTI_SZ": winreg.REG_MULTI_SZ,
}


class RegistryError(Exception):
    """Base exception for registry operations."""

    pass


class KeyNotFoundError(RegistryError):
    """Registry key does not exist."""

    pass


class ValueNotFoundError(RegistryError):
    """Registry value does not exist."""

    pass


class AccessDeniedError(RegistryError):
    """Access denied to registry key."""

    pass


def _get_hive(hive: str) -> int:
    """Convert hive name string to winreg constant."""
    hive_upper = hive.upper()
    if hive_upper not in HIVES:
        raise ValueError(f"Unknown registry hive: {hive}. Valid: {list(HIVES.keys())}")
    return HIVES[hive_upper]


@contextmanager
def open_key(
    hive: str,
    path: str,
    write: bool = False,
    create: bool = False,
) -> Generator[int, None, None]:
    """Context manager for safe registry key access.

    Args:
        hive: Registry hive name (HKLM, HKCU, etc.)
        path: Registry key path
        write: Whether to open with write access
        create: Whether to create the key if it doesn't exist

    Yields:
        Registry key handle

    Raises:
        KeyNotFoundError: If key doesn't exist and create=False
        AccessDeniedError: If access is denied
    """
    h = _get_hive(hive)
    access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    if write:
        access |= winreg.KEY_WRITE

    key = None
    try:
        if create:
            key, _ = winreg.CreateKeyEx(h, path, 0, access)
        else:
            key = winreg.OpenKeyEx(h, path, 0, access)
        yield key
    except FileNotFoundError as e:
        raise KeyNotFoundError(f"Registry key not found: {hive}\\{path}") from e
    except PermissionError as e:
        raise AccessDeniedError(f"Access denied to: {hive}\\{path}") from e
    finally:
        if key is not None:
            winreg.CloseKey(key)


def key_exists(hive: str, path: str) -> bool:
    """Check if a registry key exists.

    Args:
        hive: Registry hive name
        path: Registry key path

    Returns:
        True if key exists, False otherwise
    """
    try:
        with open_key(hive, path):
            return True
    except KeyNotFoundError:
        return False


def value_exists(hive: str, path: str, name: str) -> bool:
    """Check if a registry value exists.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name

    Returns:
        True if value exists, False otherwise
    """
    try:
        with open_key(hive, path) as key:
            winreg.QueryValueEx(key, name)
            return True
    except (KeyNotFoundError, FileNotFoundError):
        return False


def get_dword(hive: str, path: str, name: str, default: int = 0) -> int:
    """Get a DWORD value from the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        default: Default value if not found

    Returns:
        The DWORD value, or default if not found
    """
    try:
        with open_key(hive, path) as key:
            value, reg_type = winreg.QueryValueEx(key, name)
            if reg_type != winreg.REG_DWORD:
                logger.warning(
                    f"Expected REG_DWORD, got type {reg_type} for {hive}\\{path}\\{name}"
                )
            return int(value)
    except (KeyNotFoundError, FileNotFoundError):
        return default
    except (ValueError, TypeError):
        logger.warning(f"Invalid DWORD value at {hive}\\{path}\\{name}")
        return default


def set_dword(hive: str, path: str, name: str, value: int, create_key: bool = True) -> bool:
    """Set a DWORD value in the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        value: DWORD value to set
        create_key: Whether to create the key if it doesn't exist

    Returns:
        True if successful, False otherwise
    """
    try:
        with open_key(hive, path, write=True, create=create_key) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
            logger.debug(f"Set DWORD {hive}\\{path}\\{name} = {value}")
            return True
    except (RegistryError, OSError) as e:
        logger.error(f"Failed to set DWORD {hive}\\{path}\\{name}: {e}")
        return False


def get_qword(hive: str, path: str, name: str, default: int = 0) -> int:
    """Get a QWORD (64-bit) value from the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        default: Default value if not found

    Returns:
        The QWORD value, or default if not found
    """
    try:
        with open_key(hive, path) as key:
            value, reg_type = winreg.QueryValueEx(key, name)
            if reg_type != winreg.REG_QWORD:
                logger.warning(
                    f"Expected REG_QWORD, got type {reg_type} for {hive}\\{path}\\{name}"
                )
            return int(value)
    except (KeyNotFoundError, FileNotFoundError):
        return default


def set_qword(hive: str, path: str, name: str, value: int, create_key: bool = True) -> bool:
    """Set a QWORD (64-bit) value in the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        value: QWORD value to set
        create_key: Whether to create the key if it doesn't exist

    Returns:
        True if successful, False otherwise
    """
    try:
        with open_key(hive, path, write=True, create=create_key) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_QWORD, value)
            logger.debug(f"Set QWORD {hive}\\{path}\\{name} = {value}")
            return True
    except (RegistryError, OSError) as e:
        logger.error(f"Failed to set QWORD {hive}\\{path}\\{name}: {e}")
        return False


def get_string(hive: str, path: str, name: str, default: str = "") -> str:
    """Get a string value from the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        default: Default value if not found

    Returns:
        The string value, or default if not found
    """
    try:
        with open_key(hive, path) as key:
            value, reg_type = winreg.QueryValueEx(key, name)
            if reg_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                logger.warning(f"Expected string type, got {reg_type} for {hive}\\{path}\\{name}")
            return str(value)
    except (KeyNotFoundError, FileNotFoundError):
        return default


def set_string(
    hive: str,
    path: str,
    name: str,
    value: str,
    expand: bool = False,
    create_key: bool = True,
) -> bool:
    """Set a string value in the registry.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name
        value: String value to set
        expand: Use REG_EXPAND_SZ instead of REG_SZ
        create_key: Whether to create the key if it doesn't exist

    Returns:
        True if successful, False otherwise
    """
    reg_type = winreg.REG_EXPAND_SZ if expand else winreg.REG_SZ
    try:
        with open_key(hive, path, write=True, create=create_key) as key:
            winreg.SetValueEx(key, name, 0, reg_type, value)
            logger.debug(f"Set string {hive}\\{path}\\{name} = {value}")
            return True
    except (RegistryError, OSError) as e:
        logger.error(f"Failed to set string {hive}\\{path}\\{name}: {e}")
        return False


def delete_value(hive: str, path: str, name: str) -> bool:
    """Delete a registry value.

    Args:
        hive: Registry hive name
        path: Registry key path
        name: Value name to delete

    Returns:
        True if successful or value didn't exist, False on error
    """
    try:
        with open_key(hive, path, write=True) as key:
            winreg.DeleteValue(key, name)
            logger.debug(f"Deleted value {hive}\\{path}\\{name}")
            return True
    except FileNotFoundError:
        # Value doesn't exist, that's fine
        return True
    except (KeyNotFoundError, RegistryError, OSError) as e:
        logger.error(f"Failed to delete value {hive}\\{path}\\{name}: {e}")
        return False


def delete_key(hive: str, path: str) -> bool:
    """Delete a registry key (must be empty).

    Args:
        hive: Registry hive name
        path: Registry key path to delete

    Returns:
        True if successful or key didn't exist, False on error
    """
    h = _get_hive(hive)
    try:
        winreg.DeleteKey(h, path)
        logger.debug(f"Deleted key {hive}\\{path}")
        return True
    except FileNotFoundError:
        return True
    except OSError as e:
        logger.error(f"Failed to delete key {hive}\\{path}: {e}")
        return False


def create_key(hive: str, path: str) -> bool:
    """Create a registry key.

    Args:
        hive: Registry hive name
        path: Registry key path to create

    Returns:
        True if successful, False on error
    """
    try:
        with open_key(hive, path, write=True, create=True):
            logger.debug(f"Created key {hive}\\{path}")
            return True
    except (RegistryError, OSError) as e:
        logger.error(f"Failed to create key {hive}\\{path}: {e}")
        return False


def enum_values(hive: str, path: str) -> list[tuple[str, int, object]]:
    """Enumerate all values in a registry key.

    Args:
        hive: Registry hive name
        path: Registry key path

    Returns:
        List of (name, type, data) tuples

    Raises:
        KeyNotFoundError: If key doesn't exist
    """
    result = []
    with open_key(hive, path) as key:
        index = 0
        while True:
            try:
                name, data, reg_type = winreg.EnumValue(key, index)
                result.append((name, reg_type, data))
                index += 1
            except OSError:
                break
    return result


def enum_subkeys(hive: str, path: str) -> list[str]:
    """Enumerate all subkeys in a registry key.

    Args:
        hive: Registry hive name
        path: Registry key path

    Returns:
        List of subkey names

    Raises:
        KeyNotFoundError: If key doesn't exist
    """
    result = []
    with open_key(hive, path) as key:
        index = 0
        while True:
            try:
                name = winreg.EnumKey(key, index)
                result.append(name)
                index += 1
            except OSError:
                break
    return result
