# Does the uSVP success model drift with dimension on small LWE instances?

A hypothesis proposed by a language model, tested on 120 lattice reductions, and refuted.

## The question

For LWE instances small enough to solve on a laptop, two models predict the BKZ block size at which
the primal attack recovers the secret: the ADPS16 intersection point, and a probabilistic model in the
style of Dachman-Soled, Ducas, Gong and Rossi (DDGR20) that follows the success probability tour by
tour. An earlier run on 12 instances per size suggested that the probabilistic model overshoots the
observed block size by about 4, and by more at smaller sizes.

**Hypothesis.** The overshoot depends on size: the mean residual (observed minus expected block size)
is 1.0 to 4.5 block sizes more negative at n = 56 than at n = 72.
**Rival.** The overshoot is the same at both sizes (difference 0).

## The result

| | n = 56 | n = 72 |
|---|---|---|
| Instances solved | 60 of 60 | 60 of 60 |
| Mean observed block size | 19.93 | 41.53 |
| Standard deviation across instances | 4.48 | 4.94 |
| Mean residual, observed minus probabilistic expectation | -2.97 ± 0.58 | -2.41 ± 0.64 |
| Mean residual, observed minus ADPS16 point | -8.28 | -7.03 |

The difference of the two mean residuals is -0.56 ± 0.86: indistinguishable from zero and outside the
predicted window. **The hypothesis is refuted.** The trend seen earlier was sampling noise, and the
overshoot itself is closer to 2.7 than to 4.

## What this does and does not show

- These are toy instances: modulus q = 101, binary secret, lattice dimension 141 to 181. Nothing here
  bears on the security of any standardised scheme.
- The probabilistic model used is a simplified in-house implementation (see the header of
  `reduction.py`), not the reference code of DDGR20. Whether the remaining overshoot belongs to the
  model or to this implementation is an open question.
- Reduction is LLL followed by progressive BKZ, one tour per block size. Other schedules give other
  block sizes.

## Reproduce it

Tested with Python 3.13 on Linux. Everything installs into a virtual environment.

```
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python fetch_strategies.py      # fplll's BKZ strategies file, checked against its SHA-256
venv/bin/python reproduce.py --quick     # 10 instances, under 2 minutes
venv/bin/python reproduce.py --jobs 4    # all 120 instances
```

`reproduce.py` runs each instance again from its seed and compares the observed block size and both
predictions with `expected.json`. The full run takes about 20 minutes of CPU on a 2021 laptop
processor. On our machine the results are identical from run to run, with the library built from
source and with the wheels from PyPI. A different fplll version may change individual instances.

## Files

- `reduction.py`: builds one instance, reduces it, and computes both predictions.
- `reproduce.py`: runs the instances of `expected.json` and compares.
- `expected.json`: seeds and recorded results of all 120 instances, with the sample statistics.
- `fetch_strategies.py`: downloads the strategies file of fplll 5.5.0.
- `requirements.txt`: fpylll 0.6.4, numpy 2.5.4, scipy 1.18.1, cysignals 1.13.1.

## How the seeds were chosen

Not by the author of the hypothesis. They are derived from a SHA-256 of the proposal (its runs and
predictions), so they are fixed once the hypothesis is stated and cannot be picked to suit it.
