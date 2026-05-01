"""CLI entry point for slides."""

import argparse
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="slides",
        description="在终端中播放 Markdown/HTML 幻灯片",
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # slides show <file>
    show_parser = subparsers.add_parser("show", help="播放幻灯片")
    show_parser.add_argument(
        "file",
        help="Markdown 或 HTML 文件路径",
    )

    args = parser.parse_args()

    if args.command == "show":
        filepath = Path(args.file)
        if not filepath.exists():
            print(f"❌ 文件不存在: {args.file}", file=sys.stderr)
            sys.exit(1)

        from .app import SlideApp

        app = SlideApp(str(filepath))
        app.run()
    elif args.command is None:
        parser.print_help()
        sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
