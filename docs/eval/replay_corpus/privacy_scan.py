"""Pattern-based credentials and contact-data scan for the replay dataset.

This is an audit aid, not a guarantee that every sensitive value is absent. It scans
the exported JSON/JSONL/Python files and every table field in the SQLite recordings.
Credential-pattern hits fail the command; email hits are reported separately.
"""
import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

PATTERNS = {
    "private_key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "aws_access_key": re.compile(rb"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(rb"gh[pousr]_[A-Za-z0-9_]{20,}"),
    "huggingface_token": re.compile(rb"hf_[A-Za-z0-9]{20,}"),
    "openai_key": re.compile(rb"sk-[A-Za-z0-9_-]{20,}"),
    "google_api_key": re.compile(rb"AIza[0-9A-Za-z_-]{35}"),
    "bearer_or_auth": re.compile(
        rb"(?i)\b(?:bearer|authorization)\s*[:=]\s*[A-Za-z0-9_\-\.]{12,}"
    ),
    "secret_assignment": re.compile(
        rb"(?i)\b(?:api[_-]?key|secret|password|passwd)\b\s*[:=]\s*[\"']?[A-Za-z0-9_\-\.]{8,}"
    ),
    "us_ssn": re.compile(rb"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"),
    "email": re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}
CREDENTIAL_PATTERNS = set(PATTERNS) - {"email", "us_ssn"}


def row_values(root: Path):
    for name in ("model.json", "team/bench_solver.py"):
        path = root / name
        if path.exists():
            yield str(path.relative_to(root)), path.read_bytes()
    for path in sorted((root / "data").glob("*.jsonl")):
        yield str(path.relative_to(root)), path.read_bytes()
    for path in sorted((root / "recordings").glob("*.db")):
        con = sqlite3.connect(path)
        try:
            for table in [r[0] for r in con.execute(
                "select name from sqlite_master where type='table'"
            )]:
                columns = [r[1] for r in con.execute(f'pragma table_info("{table}")')]
                for row in con.execute(f'select * from "{table}"'):
                    for column, value in zip(columns, row):
                        if isinstance(value, str):
                            value = value.encode("utf-8", "replace")
                        elif not isinstance(value, bytes):
                            continue
                        yield f"{path.relative_to(root)}:{table}.{column}", value
        finally:
            con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "root",
        nargs="?",
        type=Path,
        default=Path("data/sherlock-replay-corpus"),
    )
    args = parser.parse_args()

    counts = Counter()
    samples = defaultdict(list)
    email_files = set()
    email_values = Counter()
    fields = set()
    for location, data in row_values(args.root):
        fields.add(location)
        for name, pattern in PATTERNS.items():
            if name == "email":
                matches = list(pattern.finditer(data))
                if matches:
                    email_files.add(location.split(":", 1)[0])
                    for match in matches:
                        email_values[match.group().decode("utf-8", "replace")] += 1
                    counts[name] += len(matches)
                    matches = matches[:1]
            else:
                match = pattern.search(data)
                matches = [match] if match else []
                if match:
                    counts[name] += 1
            for match in matches:
                if len(samples[name]) < 5:
                    start = max(0, match.start() - 50)
                    end = min(len(data), match.end() + 50)
                    context = data[start:end].decode("utf-8", "replace")
                    samples[name].append(
                        {"location": location, "context": context.replace("\n", " ")}
                    )

    credential_hits = sum(counts[name] for name in CREDENTIAL_PATTERNS)
    summary = {
        "scanned_fields": len(fields),
        "credential_pattern_hits": credential_hits,
        "counts": dict(sorted(counts.items())),
        "email_files": len(email_files),
        "emails": dict(sorted(email_values.items())),
        "samples": dict(samples),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    if credential_hits:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
