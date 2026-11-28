import contextlib
import os
import sys
from pathlib import Path

from src.cli.commands import build_arg_parser, make_parser
from src.db import remove_index_files
from src.git_utils import is_git_controlled
from src.utils import binary_path, get_code_parse_config_dir, get_version, is_compiled


def _require_dir(path: Path) -> Path | None:
    resolved = path.resolve()
    if not resolved.is_dir():
        print(f"Not a directory: {resolved}", file=sys.stderr)
        return None
    return resolved


def _require_indexable_root(path: Path) -> Path | None:
    root = _require_dir(path)
    if root is not None and not is_git_controlled(root):
        print(
            f"{root} is not a git repository; are you in a git repository?",
            file=sys.stderr,
        )
        root = None
    return root


def _run_init(root: Path) -> int:
    from src.db import CodeDB
    from src.processor import CodeProcessor

    db = CodeDB(root, apply_schema=False)
    try:
        db.recreate_schema()
        processor: CodeProcessor = CodeProcessor(db, root)
        processor.process(full=True)
    finally:
        db.close()
    return 0


def _run_mcp(root: Path) -> int:
    os.chdir(root)
    from src.codeparse_mcp.server import mcp

    mcp.run(transport="stdio", show_banner=False)
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "sync":
        from src.codeparse_mcp.skill import sync_skill

        sync_skill()
        return 0
    # TODO: Remove after a few releases. Migrated from reload to init.
    if len(sys.argv) > 1 and sys.argv[1] == "reload":
        sys.argv[1] = "init"
    args = build_arg_parser()
    if args.info:
        cli_path = Path(sys.argv[0]).resolve()
        print(f"Binary path: {cli_path}")
        print(f"Config directory: {get_code_parse_config_dir()}")
        return 0
    if args.version:
        print(f"codeparse version: {get_version()}")
        return 0
    if args.command == "init":
        root = _require_indexable_root(args.cwd)
        if root is None:
            return 1
        return _run_init(root)
    if args.command == "install":
        from src.cli.install_mcp import install_mcp
        from src.codeparse_mcp.skill import sync_skill

        installed = install_mcp()
        sync_skill()
        if installed is None:
            print("No MCP clients found.")
            return 0
        if not installed:
            return 1
        print("Restart the client (or reload MCP) to pick up the change.")
        return 0
    if args.command == "uninstall":
        from src.cli.install_mcp import uninstall_mcp
        from src.codeparse_mcp.skill import remove_skill

        ok = uninstall_mcp()
        remove_skill()
        remove_index_files()
        if is_compiled():
            exe = binary_path()
            old = exe.with_name(exe.name + ".old")
            try:
                with contextlib.suppress(OSError):
                    old.unlink(missing_ok=True)
                exe.replace(old)
                with contextlib.suppress(OSError):
                    old.unlink()
            except OSError as exc:
                print(f"Failed to remove binary {exe}: {exc}", file=sys.stderr)
                ok = False
            else:
                print(f"Removed binary → {exe}")
        return 0 if ok else 1
    if args.command == "update":
        from src.cli.upgrade import upgrade

        return upgrade(version=args.release_version)
    if args.command == "mcp":
        root = _require_indexable_root(args.cwd)
        if root is None:
            return 1
        return _run_mcp(root)

    make_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
