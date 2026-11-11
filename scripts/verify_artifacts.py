#!/usr/bin/env python3
"""Verify original baseline result files against the compact export."""
import argparse
import hashlib
import json
from pathlib import Path
from summarize_results import load_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact_root', type=Path)
    args = parser.parse_args()
    rows = load_records()
    failures = []
    root = args.artifact_root.resolve(strict=True)
    for row in rows:
        path = root / row['artifact_path'] / 'result.json'
        try:
            resolved = path.resolve(strict=True)
            if root not in resolved.parents:
                raise ValueError('Resolved file is outside artifact root')
            data = resolved.read_bytes()
            if hashlib.sha256(data).hexdigest() != row['result_sha256']:
                raise ValueError('SHA-256 mismatch')
            original = json.loads(data)
            for key in ('group', 'success', 'status', 'steps', 'subgoals'):
                if original[key] != row[key]:
                    raise ValueError(f'Metric mismatch: {key}')
            if sum(original['achieved']) != row['achieved']:
                raise ValueError('Subgoal progress mismatch')
        except (OSError, ValueError, KeyError, TypeError) as error:
            failures.append(f'{row["artifact_path"]}: {error}')
    if failures:
        raise SystemExit('\n'.join(failures))
    print(f'Verified {len(rows)} original result files and compact metrics.')


if __name__ == '__main__':
    main()
