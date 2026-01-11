"""WinRice reusable library modules."""

from winrice.lib.elevation import is_admin, require_admin, run_as_admin
from winrice.lib.registry import (
    get_dword,
    get_string,
    key_exists,
    set_dword,
    set_string,
    value_exists,
)

__all__ = [
    "is_admin",
    "require_admin",
    "run_as_admin",
    "get_dword",
    "get_string",
    "set_dword",
    "set_string",
    "key_exists",
    "value_exists",
]
