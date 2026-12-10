#!/usr/bin/env python3
"""Generate a festive Markdown report for unfinished-work markers."""

from __future__ import annotations

import argparse
import os
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

MARKERS = ("TODO", "FIXME", "HACK", "XXX")  # naughty-or-nice:ignore
MARKER_PATTERN = re.compile(
    r"\b(?P<marker>" + "|".join(MARKERS) + r")\b"
    r"(?:\((?P<owner>[^()\n]{1,40})\))?\s*:?[ \t]*(?P<message>.*)"
)
IGNORE_DIRECTIVE = "naughty-or-nice:ignore"
URGENT_MARKERS = frozenset(("FIXME", "HACK", "XXX"))  # naughty-or-nice:ignore
SKIP_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".next",
        ".svn",
        ".venv",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "node_modules",
        "target",
        "vendor",
        "venv",
    }
)
SOURCE_SUFFIXES = frozenset(
    {
        ".c",
        ".cc",
        ".cpp",
        ".cs",
        ".css",
        ".go",
        ".h",
        ".hpp",
        ".html",
        ".java",
        ".js",
        ".jsx",
        ".json",
        ".kt",
        ".php",
        ".py",
        ".rb",
        ".rs",
        ".sh",
        ".sql",
        ".swift",
        ".toml",
        ".ts",
        ".tsx",
        ".yaml",
        ".yml",
    }
)
SOURCE_NAMES = frozenset({"Dockerfile", "Makefile"})
MAX_FILE_BYTES = 1_000_000


@dataclass(frozen=True)
class Finding:
    marker: str
    owner: str
    path: str
    line: int
    column: int
    message: str

    @property
    def urgent(self) -> bool:
        return self.marker in URGENT_MARKERS


@dataclass(frozen=True)
class ScanResult:
    findings: tuple[Finding, ...]
    clean_files: tuple[str, ...]
    files_scanned: int


def _is_source_file(path: Path) -> bool:
    return path.name in SOURCE_NAMES or path.suffix.lower() in SOURCE_SUFFIXES


def scan_repository(repo: Path, output: Path | None = None) -> ScanResult:
    root = repo.resolve()
    output_path = output.resolve() if output else None
    findings: list[Finding] = []
    clean_files: list[str] = []
    files_scanned = 0

    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS)
        for filename in sorted(filenames):
            path = Path(directory, filename)
            if not _is_source_file(path):
                continue
            if output_path and path.resolve() == output_path:
                continue
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
                raw = path.read_bytes()
            except OSError:
                continue
            if b"\0" in raw:
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue

            relative = path.relative_to(root).as_posix()
            files_scanned += 1
            file_had_findings = False
            for line_number, line in enumerate(text.splitlines(), start=1):
                if IGNORE_DIRECTIVE in line:
                    continue
                for match in MARKER_PATTERN.finditer(line):
                    file_had_findings = True
                    findings.append(
                        Finding(
                            marker=match.group("marker"),
                            owner=(match.group("owner") or "unassigned").strip(),
                            path=relative,
                            line=line_number,
                            column=match.start() + 1,
                            message=match.group("message").strip() or "No details supplied",
                        )
                    )
            if not file_had_findings:
                clean_files.append(relative)

    findings.sort(key=lambda item: (not item.urgent, item.path, item.line, item.column))
    return ScanResult(tuple(findings), tuple(clean_files), files_scanned)


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _location_link(finding: Finding, repo: Path, output: Path) -> str:
    label = f"{finding.path}:{finding.line}"
    target = os.path.relpath(repo / finding.path, output.parent).replace(os.sep, "/")
    return f"[{label}]({quote(target)}#L{finding.line})"


def render_report(result: ScanResult, repo: Path, output: Path, now: datetime | None = None) -> str:
    timestamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    counts = Counter(finding.marker for finding in result.findings)
    affected_files = len({finding.path for finding in result.findings})
    verdict = (
        f"Naughty: {len(result.findings)} open markers need attention."
        if result.findings
        else "Nice: no open markers were found. The workshop is clear."
    )

    lines = [
        "# Guildmas Naughty-or-Nice Report",
        "",
        f"Generated by the Naughty-or-Nice sweep on {timestamp:%Y-%m-%d at %H:%M UTC}.",
        "",
        f"**Verdict:** {verdict}",
        "",
        "## Summary",
        "",
        "| Source files scanned | Open markers | Files with markers | Clean files |",
        "| ---: | ---: | ---: | ---: |",
        f"| {result.files_scanned} | {len(result.findings)} | {affected_files} | {len(result.clean_files)} |",
        "",
        "## Marker counts",
        "",
        "| Marker | Count |",
        "| --- | ---: |",
    ]
    lines.extend(f"| {marker} | {counts[marker]} |" for marker in MARKERS)
    lines.extend(["", "## Naughty list", ""])

    if result.findings:
        lines.extend(
            [
                "| Priority | Marker | Owner | Location | Details |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for finding in result.findings:
            priority = "Urgent" if finding.urgent else "Wishlist"
            lines.append(
                "| "
                + " | ".join(
                    (
                        priority,
                        finding.marker,
                        _cell(finding.owner),
                        _location_link(finding, repo, output),
                        _cell(finding.message),
                    )
                )
                + " |"
            )
    else:
        lines.append("Nothing on the naughty list.")

    lines.extend(["", "## Nice list", ""])
    if result.clean_files:
        for path in result.clean_files[:25]:
            lines.append(f"- `{path}`")
        if len(result.clean_files) > 25:
            lines.append(f"- Plus {len(result.clean_files) - 25} more clean files")
    else:
        lines.append("No clean source files in this sweep.")

    lines.extend(
        [
            "",
            "---",
            f"- Repository: `{repo.name}`",
            "- Trigger: scheduled Factory Automation (`0 9 * * *`)",
            "- Add `naughty-or-nice:ignore` on a line to exclude it.",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository to scan")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/naughty-or-nice.md"),
        help="Markdown report path",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = args.repo.resolve()
    output = args.output
    if not output.is_absolute():
        output = repo / output
    result = scan_repository(repo, output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_report(result, repo, output), encoding="utf-8")
    print(
        f"Naughty-or-nice sweep: {len(result.findings)} open markers across "
        f"{result.files_scanned} source files. Report: {output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
