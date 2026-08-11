'''Command-line interface for envaudit.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import audit_files, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='envaudit',
        description='Audit a dotenv file against a required-key schema.',
    )
    parser.add_argument('env_file', type=Path, help='dotenv file to inspect')
    parser.add_argument('schema_file', type=Path, help='dotenv file with required keys')
    parser.add_argument('--allow-extra', action='store_true', help='ignore keys not in schema')
    parser.add_argument('--json', action='store_true', help='emit machine-readable JSON')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = audit_files(args.env_file, args.schema_file, allow_extra=args.allow_extra)
    except (OSError, ValueError) as exc:
        print(f'envaudit: {exc}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.as_dict(), indent=2, sort_keys=True))
    else:
        print(render_text(result))
    return 1 if result.has_findings else 0


if __name__ == '__main__':
    raise SystemExit(main())
