#!/usr/bin/env python3
"""Summarize one projected seam from directed, visible scan-line candidates.
CSV columns: row (integer ordinal), y (scan coordinate, strictly monotone),
x (across the scan), left, right (piece IDs). Keep all candidates. For a known
empty row supply row,y,,, . No smoothing, branch choice or pass/fail score.
"""
import argparse
import csv
import json
import math
from itertools import groupby


def read(src):
    reader = csv.DictReader(src, strict=True)
    required = ['row', 'y', 'x', 'left', 'right']
    if not set(required).issubset(reader.fieldnames or []):
        raise ValueError('need row,y,x,left,right')
    if len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError('duplicate column name')
    rows, direction = {}, 0
    for line in reader:
        try:
            if None in line or any(line[k] is None for k in required):
                raise ValueError('incomplete row or unnamed extra column')
            r, y, x, a, b = [line[k].strip() for k in required]
            r, y = int(r), float(y)
            if not math.isfinite(y):
                raise ValueError('non-finite y')
            prev = next(reversed(rows), None)
            if r != prev:
                if prev is not None:
                    delta = y - rows[prev][0]
                    if r < prev or delta == 0 or delta * direction < 0:
                        raise ValueError('row must increase and y must stay monotone')
                    direction = math.copysign(1, delta)
                rows[r] = (y, [])
            station, points = rows[r]
            if station != y:
                raise ValueError('inconsistent y for one row')
            if not (x or a or b):
                point = None
            elif x and a and b and a != b and math.isfinite(float(x)):
                point = (float(x), a, b)
            else:
                raise ValueError('expected x and two distinct IDs, or all three blank')
            if points and (point is None or points[0] is None):
                raise ValueError('empty row mixed with another entry')
            points.append(point)
        except (ValueError, TypeError) as exc:
            raise ValueError(f'line {reader.line_num}: {exc}') from exc
    if not rows:
        raise ValueError('no stations')
    return rows


def run_stats(run):
    first, last = run[0], run[-1]
    out = dict(rows=[first[0], last[0]], count=len(run), changes=[])
    if len(run) < 2:
        return out
    _, y, x, *_ = first
    dy, dx = last[1] - y, last[2] - x
    chord = math.hypot(dy, dx)
    d, peak_row = max((abs((p[2]-x)*dy - (p[1]-y)*dx) / chord, p[0]) for p in run)
    out.update(max_chord_offset=d, peak_row=peak_row if d else None)
    for u, v in zip(run, run[1:]):
        if u[3:] != v[3:]:
            out['changes'].append(dict(rows=[u[0], v[0]], before=u[3:], after=v[3:],
                                       delta_x=v[2]-u[2], delta_y=v[1]-u[1]))
    return out


def analyze(rows):
    good, empty, multiple, skipped = [], [], [], []
    prev = None
    for r, (y, candidates) in rows.items():
        if prev is not None and r > prev + 1:
            skipped.append([prev + 1, r - 1])
        prev = r
        if len(candidates) > 1:
            multiple.append(r)
        elif candidates[0] is None:
            empty.append(r)
        else:
            good.append((r, y, *candidates[0]))
    runs = [run_stats([p for _, p in group])
            for _, group in groupby(enumerate(good), lambda z: z[1][0] - z[0])]
    return dict(stations=len(rows), unique=len(good), empty=empty,
                ambiguous=multiple, skipped_ranges=skipped, runs=runs)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv_path')
    args = ap.parse_args()
    try:
        with open(args.csv_path, encoding='utf-8-sig', newline='') as file:
            print(json.dumps(analyze(read(file)), indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        ap.error(str(error))
