# pqc-cryptanalysis-experiments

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

## License

MIT. The experiments rely on fplll and fpylll, which have their own licences (LGPL 2.1 or later and GPL 2 or later).
