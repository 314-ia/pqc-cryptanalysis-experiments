"""Real data for the reduction observatory: the LLL/BKZ frontier for binary-secret LWE.

For each instance (n, seed) the primal lattice is built (Kannan embedding), reduced with LLL and
then with progressive BKZ (one tour per block size, beta = 3, 4, 5, ...) until the secret is
recovered. The first block size that succeeds is recorded: that is what is OBSERVED.

On the Gram-Schmidt profile measured after LLL the same sequence is simulated with fpylll's BKZ
simulator [CN11], and two PREDICTIONS of the required block size are computed:

  * point condition [ADPS16]: sqrt(beta/d)·||v|| <= ||b*_{d-beta}||, taking the second
    intersection (the smallest beta from which the condition never stops holding);
  * probabilistic model [DDGR20]: at each tour, the probability of detecting the projection of
    the target in the last block and of lifting it block by block, with chi-squared laws.

Both treat the coordinates of the target vector v = (e | -s | 1) as i.i.d. with variance
||v||²/d. It is an in-house, simplified implementation, not the reference code of [DDGR20].

For one seed and a few n, the measured and simulated profiles are stored at every step.

Run with the .venv-g6k Python:   reduction.py output.json [processes]
"""
import json
import math
import os
import platform
import random
import sys
import time
from datetime import UTC, datetime
from multiprocessing import Pool

import fpylll
import numpy as np
import scipy
from fpylll import BKZ, FPLLL, GSO, LLL, IntegerMatrix
from fpylll.tools.bkz_simulator import simulate
from scipy.stats import chi2

# BKZ pruning strategies. The fpylll wheel on PyPI does not ship fplll's strategies file, so this
# copy of the program looks for one next to it (see fetch_strategies.py) or in FPLLL_STRATEGIES
# before falling back to the path compiled into the library.
_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'default.json')
STRATEGIES = os.environ.get('FPLLL_STRATEGIES') or (_LOCAL if os.path.isfile(_LOCAL) else BKZ.DEFAULT_STRATEGY)

Q = 101
SIZES = tuple(range(32, 73, 4))
SEEDS = tuple(range(20))
BETA_MAX = 60
BETAS = tuple(range(3, BETA_MAX + 1))
PROFILE_SEED = 0
PROFILE_SIZES = (40, 48, 56, 64)


def instance(n, seed):
    """Primal lattice basis, secret and error of an LWE instance (m = 1.5 n samples)."""
    m = 3 * n // 2
    rng = random.Random(1000 * n + seed)
    A = [[rng.randrange(Q) for _ in range(n)] for _ in range(m)]
    s = [rng.randrange(2) for _ in range(n)]
    e = [rng.choice((-1, 0, 1)) for _ in range(m)]
    b = [(sum(x * y for x, y in zip(row, s)) + err) % Q for row, err in zip(A, e)]
    d = m + n + 1
    B = IntegerMatrix(d, d)
    for i in range(m):
        B[i, i] = Q
    for j in range(n):
        for i in range(m):
            B[m + j, i] = A[i][j]
        B[m + j, m + j] = 1
    for i in range(m):
        B[d - 1, i] = b[i]
    B[d - 1, d - 1] = 1
    return B, s, e


def gso_norms2(B):
    M = GSO.Mat(B)
    M.update_gso()
    return [M.get_r(i, i) for i in range(B.nrows)]


def log_profile(r):
    """log2 ||b*_i|| from the squared norms."""
    return [round(0.5 * math.log2(x), 3) for x in r]


def recovered(B, s):
    d, n = B.nrows, len(s)
    m = d - n - 1
    for row in range(d):
        last = int(B[row, d - 1])
        if abs(last) == 1 and [-last * int(B[row, m + j]) for j in range(n)] == s:
            return True
    return False


def conditional_chi2(d1, d2, lt, l2):
    """P[chi2 with d1+d2 degrees <= lt | its first d2 degrees sum to <= l2], by numerical integration."""
    pe2 = chi2.cdf(l2, d2)
    if pe2 <= 0:
        return 0.0
    steps = 5 * (d1 + d2)
    edges = np.linspace(0.0, l2, steps + 1)
    weights = np.diff(chi2.cdf(edges, d2)) / pe2
    mids = (edges[:-1] + edges[1:]) / 2
    return float(np.sum(weights * chi2.cdf(lt - mids, d1)))


def success_probability(r, beta, sigma2):
    """Probability that one BKZ-beta tour on profile r finds and lifts the target."""
    d = len(r)
    p = float(chi2.cdf(r[d - beta] / sigma2, beta))
    j = 2
    while p > 0:
        i = d - j * (beta - 1) - 1
        if i < 0:
            break
        known = d - i - (beta - 1)          # coordinates already bounded by the previous condition
        p *= conditional_chi2(beta - 1, known, r[i] / sigma2, r[i + beta - 1] / sigma2)
        j += 1
    return p


def predict(r_lll, target2):
    """Simulates progressive BKZ from the LLL profile and returns both predictions."""
    d = len(r_lll)
    sigma2 = target2 / d
    r = list(r_lll)
    point = 2 if 2 / d * target2 <= r[d - 2] else None
    remaining = 1.0 - success_probability(r, 2, sigma2)
    cumulative = {2: 1.0 - remaining}
    expected = 2 * (1.0 - remaining)
    simulated = {}
    for beta in BETAS:
        r, _ = simulate(r, BKZ.Param(block_size=beta, max_loops=1))
        simulated[beta] = list(r)
        if beta / d * target2 <= r[d - beta]:
            point = beta if point is None else point
        else:
            point = None
        p = success_probability(r, beta, sigma2)
        expected += beta * remaining * p
        remaining *= 1.0 - p
        cumulative[beta] = 1.0 - remaining
    expected += BETA_MAX * remaining      # remaining mass assigned to the simulated cap
    median = next((beta for beta, c in cumulative.items() if c >= 0.5), None)
    return {'point': point, 'expected': round(expected, 2), 'median': median,
            'cumulative': {beta: round(c, 4) for beta, c in cumulative.items()}}, simulated


def run(job):
    n, seed = job
    FPLLL.set_random_seed(1000 * n + seed)
    B, s, e = instance(n, seed)
    d = B.nrows
    target2 = sum(x * x for x in e) + sum(s) + 1
    keep = seed == PROFILE_SEED and n in PROFILE_SIZES
    measured = {'input': log_profile(gso_norms2(B))} if keep else {}

    t0 = time.perf_counter()
    LLL.reduction(B)
    elapsed = time.perf_counter() - t0
    r_lll = gso_norms2(B)
    ok = recovered(B, s)
    steps = [{'beta': 2, 'seconds': round(elapsed, 3), 'recovered': ok}]
    if keep:
        measured['2'] = log_profile(r_lll)
    prediction, simulated = predict(r_lll, target2)

    observed = 2 if ok else None
    for beta in BETAS:
        if observed is not None:
            break
        t0 = time.perf_counter()
        BKZ.reduction(B, BKZ.Param(block_size=beta, strategies=STRATEGIES,
                                   max_loops=1, flags=BKZ.MAX_LOOPS))
        elapsed += time.perf_counter() - t0
        ok = recovered(B, s)
        steps.append({'beta': beta, 'seconds': round(elapsed, 3), 'recovered': ok})
        if keep:
            measured[str(beta)] = log_profile(gso_norms2(B))
        if ok:
            observed = beta

    result = {'n': n, 'm': d - n - 1, 'd': d, 'seed': seed,
              'target_norm': round(math.sqrt(target2), 4),
              'observed_beta': observed, 'seconds': round(elapsed, 3),
              'predicted_point': prediction['point'], 'predicted_expected': prediction['expected'],
              'predicted_median': prediction['median'], 'cumulative': prediction['cumulative'],
              'steps': steps}
    if keep:
        shown = [b for b in BETAS if str(b) in measured]
        result['profiles'] = {'measured': measured,
                              'simulated': {str(b): log_profile(simulated[b]) for b in shown}}
    return result


def one(n, seed, out):
    """A single instance, for a run launched from the workbench."""
    if n not in SIZES:
        sys.exit(f'n must be one of {list(SIZES)}')
    start = time.perf_counter()
    result = run((n, seed))
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'instance': result, 'wall_seconds': round(time.perf_counter() - start, 2),
                   'family': {'q': Q, 'beta_max': BETA_MAX},
                   'versions': {'fpylll': fpylll.__version__, 'scipy': scipy.__version__,
                                'python': platform.python_version()}}, f, ensure_ascii=False)


def main():
    if sys.argv[1] == '--one':
        return one(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    out = sys.argv[1]
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) // 2)
    jobs = [(n, seed) for n in reversed(SIZES) for seed in SEEDS]
    start = time.perf_counter()
    with Pool(procs) as pool:
        instances = pool.map(run, jobs, chunksize=1)
    instances.sort(key=lambda r: (r['n'], r['seed']))
    cpu = ''
    try:
        with open('/proc/cpuinfo') as f:
            cpu = next((line.split(':', 1)[1].strip() for line in f if line.startswith('model name')), '')
    except OSError:
        pass
    snapshot = {
        'meta': {
            'generated_at': datetime.now(UTC).isoformat(timespec='seconds'),
            'wall_seconds': round(time.perf_counter() - start, 1),
            'processes': procs,
            'host': {'cpu': cpu, 'machine': platform.machine(), 'kernel': platform.release()},
            'engine': {'name': '.venv-g6k', 'python': platform.python_version(),
                       'fpylll': fpylll.__version__, 'scipy': scipy.__version__,
                       'float_type': 'double'},
            'family': {'q': Q, 'secret': 'uniform on {0, 1}', 'error': 'uniform on {-1, 0, 1}',
                       'samples': 'm = 1.5 n', 'embedding': 'Kannan, d = m + n + 1',
                       'sizes': list(SIZES), 'seeds': len(SEEDS)},
            'schedule': {'lll': 'LLL, recorded as beta = 2', 'beta_max': BETA_MAX,
                         'tours_per_beta': 1,
                         'strategies': 'fplll default pruning strategies'},
            'prediction': {
                'simulator': 'fpylll.tools.bkz_simulator.simulate [CN11], one tour per beta, '
                             'from the profile measured after LLL',
                'point': 'sqrt(beta/d)·||v|| <= ||b*_{d-beta}||, second intersection [ADPS16]',
                'probabilistic': 'detection in the last block and block-wise lifting with chi-squared '
                                 'laws [DDGR20]; the expected beta and the median are reported',
                'assumption': 'coordinates of v treated as i.i.d. with variance ||v||²/d',
                'status': 'in-house simplified implementation; not the reference code',
            },
            'references': {
                'CN11': 'Chen, Nguyen. BKZ 2.0: Better Lattice Security Estimates. ASIACRYPT 2011.',
                'ADPS16': 'Alkim, Ducas, Pöppelmann, Schwabe. Post-quantum Key Exchange: A New Hope. '
                          'USENIX Security 2016.',
                'DDGR20': 'Dachman-Soled, Ducas, Gong, Rossi. LWE with Side Information: Attacks and '
                          'Concrete Security Estimation. CRYPTO 2020.',
            },
            'profile_seed': PROFILE_SEED,
            'profile_sizes': list(PROFILE_SIZES),
        },
        'instances': instances,
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, ensure_ascii=False, separators=(',', ':'))
    solved = sum(r['observed_beta'] is not None for r in instances)
    print(f'{len(instances)} instances, {solved} solved, {snapshot["meta"]["wall_seconds"]} s -> {out}')


if __name__ == '__main__':
    main()
