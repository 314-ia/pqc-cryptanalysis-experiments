#!/usr/bin/env python3
"""Reproduce the experiment: run every instance again and compare with the recorded results.

    python reproduce.py            all 120 instances (about 20 minutes on one core of a 2021 laptop CPU)
    python reproduce.py --quick    the first 5 instances of each size (under 2 minutes)
    python reproduce.py --jobs 4   run 4 instances at a time

Each instance runs in its own process with one BLAS thread. Exit status 0 means every instance gave
the recorded block size and predictions.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ('observed_beta', 'predicted_point', 'predicted_expected')


def run_instance(job):
    n, seed = job
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'out.json'
        subprocess.run([sys.executable, str(HERE / 'reduction.py'), '--one', str(n), str(seed), str(out)],
                       check=True, env=env, cwd=tmp)
        return json.loads(out.read_text())['instance']


def statistics(instances):
    done = [r for r in instances if r['observed_beta'] is not None]
    observed = [r['observed_beta'] for r in done]
    mean = sum(observed) / len(observed)
    gap = [r['observed_beta'] - r['predicted_expected'] for r in done]
    sd = math.sqrt(sum((x - mean) ** 2 for x in observed) / (len(observed) - 1))
    return {'instances': len(instances), 'recovered': len(done), 'mean_observed_beta': round(mean, 4),
            'std_observed_beta': round(sd, 4), 'mean_gap_expected': round(sum(gap) / len(gap), 4),
            'se_mean_gap': round(sd / math.sqrt(len(done)), 4)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--quick', action='store_true', help='only the first 5 instances of each size')
    parser.add_argument('--jobs', type=int, default=1, help='instances run at the same time (default 1)')
    args = parser.parse_args()
    expected = json.loads((HERE / 'expected.json').read_text())
    mismatches, summary = 0, []
    for sample in expected['samples']:
        recorded = sample['instances'][:5] if args.quick else sample['instances']
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            results = list(pool.map(run_instance, [(sample['n'], r['seed']) for r in recorded]))
        for was, now in zip(recorded, results):
            same = all(was[f] == now[f] for f in FIELDS)
            mismatches += not same
            print(f"n={sample['n']} seed={was['seed']:>6}  observed beta {now['observed_beta']:>2}  "
                  f"expected {now['predicted_expected']:>5}  point {now['predicted_point']:>2}  "
                  + ('same as recorded' if same else f"DIFFERS from recorded {[was[f] for f in FIELDS]}"), flush=True)
        summary.append((sample['n'], statistics(results), sample['statistics']))
    print()
    for n, now, was in summary:
        print(f"n = {n}: {now['recovered']}/{now['instances']} recovered, mean observed beta {now['mean_observed_beta']}, "
              f"sd {now['std_observed_beta']}, mean residual (observed - expected) {now['mean_gap_expected']} "
              f"+/- {now['se_mean_gap']}" + ('' if args.quick else f"   [recorded: {was['mean_gap_expected']}]"))
    if len(summary) == 2 and not args.quick:
        (_, a, _), (_, b, _) = summary
        diff = a['mean_gap_expected'] - b['mean_gap_expected']
        se = math.sqrt(a['se_mean_gap'] ** 2 + b['se_mean_gap'] ** 2)
        print(f"difference of mean residuals: {diff:.2f} +/- {se:.2f}   (hypothesis: between -4.5 and -1.0; rival: 0)")
    print('\nAll instances match the recorded results.' if not mismatches
          else f'\n{mismatches} instance(s) differ from the recorded results.')
    sys.exit(1 if mismatches else 0)


if __name__ == '__main__':
    main()
