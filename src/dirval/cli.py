from __future__ import annotations

import argparse

from dirval.core import create_stamp_file, validate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dirval",
        description="Create and validate a directory stamp.",
    )
    parser.add_argument("path", type=str, help="Path of the directory")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stamp", action="store_true", help="Create a stamp of all names in the directory")
    group.add_argument(
        "--stamp-content",
        action="store_true",
        help="Create a stamp of all names and contents; it reads every file, now and at every validation",
    )
    group.add_argument("--validate", action="store_true", help="Validate the directory")

    return parser


def main() -> None:
    args = build_parser().parse_args()

    if args.stamp or args.stamp_content:
        create_stamp_file(args.path, content=args.stamp_content)
    else:
        validate(args.path)


if __name__ == "__main__":
    main()
