# Reasoned Absence

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25051098.svg)](https://doi.org/10.5281/zenodo.25051098)

**Null values that say why they are missing, and a checker that makes sure every reason is handled.**

Null pointer exceptions happen because one value, `null`, stands for many different situations
(not found, not loaded yet, not applicable, hidden, failed...) and carries no explanation.
Reasoned Absence replaces it with absence that carries a **reason** and an **origin**, and a
checker that refuses any program that could use an absent value without a handler for its reason.

```
policy for getProfile {
  NotFound      -> fail "404: user not found"
  Unavailable   -> propagate
  NotApplicable -> default "(none)"
}
```

Instead of `NullPointerException at handle:1: 'c' is null`, you get
`App.db was never set during Startup [absent(Pending) from new App at main:0]`.

> **Status: research prototype.** This repository contains a model-language prototype and its
> test results, plus a first TypeScript library in [`typescript/`](typescript/README.md). Neither is
> ready for production use yet.

## Read first

- [Concept note](docs/CONCEPT_NOTE.md): the idea, prior work, results and limitations
- [Results](RESULTS.md): full figures from the experiments

## Results at a glance

| Test | Result |
| --- | --- |
| 19 example programs × 72 scenarios | All verdicts as expected; 0 unhandled absences in accepted programs |
| 50,000 randomly generated programs | 0 unhandled absences in 81,312 runs of accepted programs |
| Security tests | 23 of 23 pass |
| TypeScript: 15,000 generated programs | 0 misbehaviours in 15,984 runs of accepted programs |
| 13 real bugs from Hono, Excalidraw, Mermaid | TypeScript strict 0; Reasoned Absence 0.3: 4, 3 of them missed by all other tools; 0.4: 6 (designed from these bugs) ([details](evaluation/real-bugs/RESULTS.md)) |
| 14 fresh bugs from tRPC, TanStack Query, NestJS, tldraw, Zod (pre-registered) | TypeScript strict 0; strictest 2; typescript-eslint 1; Reasoned Absence 0.4: 4, 3 of them missed by all other tools ([details](evaluation/fresh-bugs/RESULTS.md)) |
| TypeScript: 19 example programs | Same accept/reject verdicts as the prototype (P06 at run time, P11 by lint rule: see results) |

## Repository layout

| Path | Contents |
| --- | --- |
| `ra/ir.py` | Model language and the standard absence reasons |
| `ra/verifier.py` | The checker: forward dataflow analysis with implementation limits |
| `ra/runtime.py` | Interpreters for ordinary null semantics and Reasoned Absence semantics |
| `ra/policy.py` | Boundary policy validation (policies are data, never code) |
| `ra/cert.py` | Untrusted certificates and threshold-signed checker releases |
| `examples/corpus.py` | 19 example programs and 72 scenarios |
| `tests/` | Corpus run, randomised soundness test, security tests |
| `results/` | JSON output of the last run |
| `docs/CONCEPT_NOTE.md` | Concept note |
| `evaluation/real-bugs/` | Phase 3: 13 real bugs, method, results |
| `evaluation/fresh-bugs/` | Pre-registered study of version 0.4 on 14 fresh bugs: protocol, candidate log, results |
| `typescript/` | TypeScript library, its tests and randomised soundness test ([README](typescript/README.md)) |

## Running the tests

Requires Python 3.10 or later and the `cryptography` package (`pip install cryptography`).

```
python3 tests/run_corpus.py
python3 tests/fuzz_soundness.py 50000
python3 tests/fuzz_soundness.py --weakened
python3 tests/security_tests.py
```

`--weakened` plants a bug in the checker to confirm the randomised test can detect violations.

## Feedback wanted

The most useful feedback right now:

1. Prior work this overlaps with that is not cited in the concept note.
2. Real bugs in your own projects that this would, or would not, have caught.
3. Problems with the soundness argument or the security model.

Please open an issue, or email the author. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Citing

Sampathkumar, K. (2026). *Reasoned Absence: null values that carry a reason and an origin* (Version 0.4.0). Zenodo. https://doi.org/10.5281/zenodo.25051098

See also [CITATION.cff](CITATION.cff), or use the "Cite this repository" button on GitHub.

## License

Code: [Apache License 2.0](LICENSE). Concept note and documentation:
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Author: Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
([ORCID 0009-0005-5615-015X](https://orcid.org/0009-0005-5615-015X)).
Developed with the assistance of Claude (Anthropic); see the concept note's acknowledgements.
