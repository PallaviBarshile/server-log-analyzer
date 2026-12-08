#!/usr/bin/env python3
"""Server Log File Analyzer.

Reads a text log where every non-blank line has the form ``METHOD PATH STATUS``
and prints a summary: valid/malformed line counts, 4xx and 5xx totals, and the
top five most requested paths.

Usage:
    python log_analyzer.py <logfile>

Exit codes:
    0  success
    2  the file could not be read (missing, directory, permission, I/O error)
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Tuple

TOP_N = 5
MIN_STATUS, MAX_STATUS = 100, 599
EXIT_OK, EXIT_FILE_ERROR = 0, 2

# ASCII digits only: rejects "+200", "-5", "20.0" and non-ASCII digits.
_STATUS_RE = re.compile(r"[0-9]+")


@dataclass
class Summary:
    """Aggregated results of analysing a log."""

    valid: int = 0
    malformed: int = 0
    client_errors: int = 0  # 4xx
    server_errors: int = 0  # 5xx
    paths: Counter = field(default_factory=Counter)

    def top(self, n: int = TOP_N) -> List[Tuple[str, int]]:
        """Return the n most requested paths: count descending, then path A-Z."""
        return sorted(self.paths.items(), key=lambda item: (-item[1], item[0]))[:n]


def parse_line(line: str) -> Optional[Tuple[str, str, int]]:
    """Parse one line into ``(method, path, status)``.

    The query string is removed from the path. Returns ``None`` when the line
    is malformed: not exactly three fields, a path that does not start with
    "/", or a status that is not an integer in 100-599.
    """
    parts = line.split()
    if len(parts) != 3:
        return None
    method, path, status = parts
    if not path.startswith("/"):
        return None
    if not _STATUS_RE.fullmatch(status):
        return None
    code = int(status)
    if not MIN_STATUS <= code <= MAX_STATUS:
        return None
    return method, path.split("?", 1)[0], code


def analyze(lines: Iterable[str]) -> Summary:
    """Analyse an iterable of log lines. Blank lines are ignored."""
    summary = Summary()
    for raw in lines:
        if not raw.strip():
            continue
        parsed = parse_line(raw)
        if parsed is None:
            summary.malformed += 1
            continue
        _, path, code = parsed
        summary.valid += 1
        summary.paths[path] += 1
        if 400 <= code <= 499:
            summary.client_errors += 1
        elif 500 <= code <= 599:
            summary.server_errors += 1
    return summary


def format_summary(summary: Summary) -> str:
    """Render a Summary as the text report printed by the CLI."""
    lines = [
        f"Total valid requests: {summary.valid}",
        f"Malformed lines: {summary.malformed}",
        f"4xx responses: {summary.client_errors}",
        f"5xx responses: {summary.server_errors}",
        f"Top {TOP_N} paths:",
    ]
    top = summary.top()
    if top:
        lines.extend(f"  {path} {count}" for path, count in top)
    else:
        lines.append("  (none)")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="log_analyzer.py",
        description="Summarize a simple HTTP log (lines: METHOD PATH STATUS).",
    )
    parser.add_argument("logfile", help="path to the log file to analyze")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        # utf-8-sig transparently drops a BOM; bad bytes never crash the tool.
        with open(args.logfile, "r", encoding="utf-8-sig", errors="replace") as handle:
            summary = analyze(handle)
    except FileNotFoundError:
        print(f"Error: file not found: {args.logfile}\n"
              "Check the path and try again.", file=sys.stderr)
        return EXIT_FILE_ERROR
    except IsADirectoryError:
        print(f"Error: {args.logfile} is a directory, not a file.", file=sys.stderr)
        return EXIT_FILE_ERROR
    except PermissionError:
        print(f"Error: permission denied reading {args.logfile}.", file=sys.stderr)
        return EXIT_FILE_ERROR
    except OSError as exc:
        print(f"Error: could not read {args.logfile}: {exc.strerror or exc}",
              file=sys.stderr)
        return EXIT_FILE_ERROR
    print(format_summary(summary))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
