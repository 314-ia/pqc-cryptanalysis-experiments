# pqc-cryptanalysis-experiments

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25140876.svg)](https://doi.org/10.5281/zenodo.25140876)
[![license: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Reproducible experiments on the concrete security of post-quantum cryptography: attack-cost
estimates for the NIST schemes and lattice-reduction experiments on instances small enough to run
on a laptop.

Each folder is one experiment that was published with a write-up. It contains the program, the
seeds, the recorded results and a script that runs everything again and compares. Only open-source
tools are needed.

| Experiment | Question | Outcome |
|---|---|---|
| [2026-11-toy-usvp-offset](2026-11-toy-usvp-offset/) | Does the uSVP success model drift with dimension on small LWE instances? | Hypothesis refuted: no drift; the model overshoots by about 2.7 block sizes |

## How these experiments are run

They come from a research workbench in which a language model proposes a falsifiable hypothesis
together with the runs that test it and numeric predictions. Fixed rules and a second model decide
whether the proposal is worth running; the runs are then executed locally and the verdict is
computed from the numbers alone. Seeds of random experiments are derived from the proposal itself,
so the author of a hypothesis cannot choose them. Refuted hypotheses are kept and published like
the others.

## Scope

Estimates depend on cost models and heuristic assumptions. Reduction experiments use toy
parameters. Nothing here is a claim that a standardised scheme is weaker than its specification
says; where a result concerns only the tools used to measure security, the write-up says so.

## How to cite

Archived on Zenodo: [doi:10.5281/zenodo.25140876](https://doi.org/10.5281/zenodo.25140876) (all versions; v1.0.0 is
[10.5281/zenodo.25140877](https://doi.org/10.5281/zenodo.25140877)). Citation metadata is in [CITATION.cff](CITATION.cff).

## About

Published by the research division of [I-314](https://i-314.com), which works on post-quantum migration and AI
cybersecurity. Related open work: [Q-MONITOR-314](https://qmonitor.i-314.com), an observatory of post-quantum key
exchange on institutional websites ([code](https://github.com/314-ia/q-monitor-314)), and the
[I-314 open-source page](https://i-314.com/open-source.html#pqc-cryptanalysis-experiments).
Background on the schemes: [What is post-quantum cryptography?](https://i-314.com/post-quantum-cryptography.html).
Hands-on labs on lattices and LWE: [Q-LAB-314](https://i-314.com/q-lab.html).

## License

MIT. The experiments rely on fplll and fpylll, which have their own licences (LGPL 2.1 or later and GPL 2 or later).
