#!/usr/bin/env python3
"""Validate and summarize the committed baseline cohort (standard library only)."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_records():
    folder = ROOT / 'experiments' / 'astra-baseline36'
    rows = json.loads((folder / 'episodes.json').read_text())
    config = json.loads((ROOT / 'configs' / 'astra-baseline36.json').read_text())
    if len(rows) != config['expected_episodes']:
        raise ValueError('Incorrect cohort size')
    ids, keys = set(), set()
    tasks = defaultdict(set)
    for row in rows:
        key = (row['environment'], row['task'], row['repeat'])
        if row['episode_id'] in ids or key in keys:
            raise ValueError('Duplicate episode')
        ids.add(row['episode_id'])
        keys.add(key)
        tasks[key[:2]].add(row['repeat'])
        if row['group'] != 'A' or type(row['success']) is not bool:
            raise ValueError('Invalid group or success field')
        if row['success'] != (row['status'] == 'success'):
            raise ValueError('Success/status mismatch')
        if not 0 <= row['achieved'] <= row['subgoals'] or row['steps'] < 0:
            raise ValueError('Invalid progress or steps')
        path = Path(row['artifact_path'])
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Unsafe relative artifact path')
        digest = row['result_sha256']
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Invalid SHA-256')
    expected_tasks = {(r['environment'], r['task']) for r in config['tasks']}
    repeats = set(range(1, config['repeats_per_task'] + 1))
    if set(tasks) != expected_tasks or any(r != repeats for r in tasks.values()):
        raise ValueError('Task/repetition coverage mismatch')
    with (folder / 'episodes.csv').open(newline='') as stream:
        exported = list(csv.DictReader(stream))
    expected = [{k: str(v) for k, v in row.items()} for row in rows]
    if exported != expected:
        raise ValueError('CSV and JSON differ')
    return rows


def main():
    rows = load_records()
    successes = sum(row['success'] for row in rows)
    print(f'Total: {successes}/{len(rows)} ({successes / len(rows):.1%})')
    groups = defaultdict(list)
    for row in rows:
        groups[(row['environment'], row['task'])].append(row)
    for (env, task), group in sorted(groups.items()):
        print(f'{env}/{task}: {sum(r["success"] for r in group)}/{len(group)}')
    print('Terminal statuses:', dict(sorted(Counter(r['status'] for r in rows).items())))


if __name__ == '__main__':
    main()
