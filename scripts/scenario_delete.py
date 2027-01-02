"""Delete one explicitly confirmed local scenario without changing Azure resources."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
from pathlib import Path

from scenario_catalog import valid_slug

ROOT = Path(__file__).resolve().parents[1]


def present(path: Path) -> bool:
    return os.path.lexists(path)


def redirected(path: Path) -> bool:
    if not present(path):
        return False
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def retry_readonly_windows(function, path: str, error: OSError) -> None:
    if os.name != "nt" or not isinstance(error, PermissionError) or error.winerror != 5:
        raise error
    if function not in (os.unlink, os.rmdir):
        raise error

    import ctypes
    from ctypes import wintypes

    class BasicInfo(ctypes.Structure):
        _fields_ = [
            ("created", ctypes.c_longlong),
            ("accessed", ctypes.c_longlong),
            ("written", ctypes.c_longlong),
            ("changed", ctypes.c_longlong),
            ("attributes", wintypes.DWORD),
        ]

    class AttributeTagInfo(ctypes.Structure):
        _fields_ = [("attributes", wintypes.DWORD), ("tag", wintypes.DWORD)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.GetFileInformationByHandleEx.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel.SetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL

    target = Path(path)
    if not target.is_absolute():
        raise error
    handles = []
    try:
        # Pin every parent against renames so a junction cannot redirect the attribute change.
        for component in (*reversed(target.parents), target):
            access = 0x180 if component == target else 0x80
            handle = kernel.CreateFileW(str(component), access, 3, None, 3, 0x02200000, None)
            if handle == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            handles.append(handle)
            tag = AttributeTagInfo()
            if not kernel.GetFileInformationByHandleEx(handle, 9, ctypes.byref(tag), ctypes.sizeof(tag)):
                raise ctypes.WinError(ctypes.get_last_error())
            if tag.attributes & 0x400:
                raise error

        basic = BasicInfo()
        if not kernel.GetFileInformationByHandleEx(handles[-1], 0, ctypes.byref(basic), ctypes.sizeof(basic)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not basic.attributes & 1:
            raise error
        basic.created = basic.accessed = basic.written = basic.changed = 0
        basic.attributes = (basic.attributes & ~1) or 0x80
        if not kernel.SetFileInformationByHandle(handles[-1], 0, ctypes.byref(basic), ctypes.sizeof(basic)):
            raise ctypes.WinError(ctypes.get_last_error())
        kernel.CloseHandle(handles.pop())
        function(path)
    finally:
        for handle in reversed(handles):
            kernel.CloseHandle(handle)


def rmtree_onerror(function, path: str, exc_info: tuple) -> None:
    retry_readonly_windows(function, path, exc_info[1])


def local_parent(root: Path, *parts: str) -> Path:
    path = root.joinpath(*parts)
    if path.resolve() != root.resolve().joinpath(*parts):
        raise ValueError(f"Refusing a redirected scenario parent: {path}")
    return path


def orphan_workspace(root: Path, slug: str) -> Path:
    if not valid_slug(slug):
        raise ValueError("Invalid scenario name.")
    root = root.resolve()
    workspace = local_parent(root, "generated-scenarios") / slug
    for name in (".fbcbuilder-portal", ".hackbuilder-portal"):
        if (present(local_parent(root, name, "scenarios") / slug)
                or present(local_parent(root, name, "projects") / f"{slug}.json")):
            raise ValueError("Scenario state or history still exists; inspect it before removing this folder.")
    if present(workspace):
        raise ValueError("A scenario workspace still exists; use the normal scenario deletion instead.")
    parent = root.parent / "azd-projects"
    if parent.resolve() != parent:
        raise ValueError("The adjacent azd-projects directory is redirected; no files were deleted.")
    external = parent / slug
    if redirected(external) or not external.is_dir() or external.resolve() != external:
        raise ValueError("The adjacent workspace is not an unlinked regular directory.")
    return external


def orphan_identity(path: Path) -> str:
    info = path.stat()
    return f"{info.st_dev}:{info.st_ino}:{info.st_mtime_ns}"


def delete_orphan(root: Path, slug: str, confirmation: str, expected_identity: str) -> dict:
    if not valid_slug(slug) or confirmation != slug:
        raise ValueError("Type the exact scenario name to confirm deletion.")
    external = orphan_workspace(root, slug)
    if not isinstance(expected_identity, str) or orphan_identity(external) != expected_identity:
        raise ValueError("The folder changed since it was presented. Retry the import and review it again.")
    try:
        shutil.rmtree(external)
    except OSError as error:
        raise RuntimeError(f"Folder deletion did not complete; some files may already have been removed: {error}") from error
    return {"projectSlug": slug, "status": "deleted",
            "message": "Unlinked local workspace deleted. Azure resources and editor chats were not changed."}


def delete(root: Path, slug: str, confirmation: str) -> dict:
    if not valid_slug(slug) or confirmation != slug:
        raise ValueError("Type the exact scenario name to confirm deletion.")
    root = root.resolve()
    generated = local_parent(root, "generated-scenarios")
    workspace = generated / slug
    external_parent = root.parent / "azd-projects"
    if external_parent.resolve() != external_parent:
        raise ValueError("The adjacent azd-projects directory is redirected; no files were deleted.")
    external = external_parent / slug
    linked = redirected(workspace)
    if linked:
        if workspace.resolve() != external or redirected(external):
            raise ValueError("The scenario link does not target its expected adjacent project folder.")
    elif present(workspace) and (not workspace.is_dir() or workspace.resolve() != workspace):
        raise ValueError("The scenario workspace is not a regular local directory.")
    if not linked and present(external):
        raise ValueError(
            f"An unlinked folder also exists at {external}. Inspect it before deleting this scenario; "
            "no files were deleted."
        )

    states = []
    records = []
    for name in (".fbcbuilder-portal", ".hackbuilder-portal"):
        parent = local_parent(root, name, "scenarios")
        saved = parent / slug
        if redirected(saved) or (present(saved) and not saved.is_dir()):
            raise ValueError(f"Scenario state is not a regular directory: {saved}")
        states.append(saved)
        projects = local_parent(root, name, "projects")
        record = projects / f"{slug}.json"
        if redirected(record) or (present(record) and not record.is_file()):
            raise ValueError(f"Scenario history is not a regular file: {record}")
        if record.is_file():
            history = json.loads(record.read_text(encoding="utf-8"))
            if not isinstance(history, dict):
                raise ValueError(f"Cannot verify scenario history: {record}")
            if history.get("writer"):
                raise ValueError("A legacy worker owns this scenario. Stop it before deleting.")
        records.append(record)
    if not present(workspace) and not any(present(path) for path in states):
        raise FileNotFoundError("The selected scenario no longer exists.")
    if linked and present(external) and not external.is_dir():
        raise ValueError("The adjacent scenario target is not a directory.")

    try:
        if linked:
            if present(external):
                shutil.rmtree(external, onerror=rmtree_onerror)
            if workspace.is_symlink():
                workspace.unlink()
            else:
                os.rmdir(workspace)
        elif present(workspace):
            shutil.rmtree(workspace, onerror=rmtree_onerror)
        for saved in states:
            if present(saved):
                shutil.rmtree(saved, onerror=rmtree_onerror)
        for record in records:
            if present(record):
                try:
                    os.unlink(record)
                except OSError as error:
                    retry_readonly_windows(os.unlink, str(record), error)
    except OSError as error:
        raise RuntimeError(f"Deletion did not complete; some local files may already have been removed: {error}") from error
    return {"projectSlug": slug, "status": "deleted",
            "message": "Local scenario deleted. Azure resources and editor chat history were not changed."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", help="Exact scenario name")
    parser.add_argument("--confirm", required=True, help="Scenario name manually typed by the user")
    args = parser.parse_args()
    try:
        print(json.dumps(delete(ROOT, args.project, args.confirm)))
        return 0
    except (OSError, ValueError, TypeError, RuntimeError) as error:
        print(f"Scenario deletion failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
