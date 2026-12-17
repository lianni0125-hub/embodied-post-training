# Reproduce the evidence

[English](../README.md) · [简体中文](../README.zh-CN.md) · [Paper](paper.pdf)

## Choose a level

| Goal | Command | Inputs |
|---|---|---|
| Learn the protocol | `python -m examples.learn` | Synthetic profile feedback |
| Trace Figure 2 | `python -m examples.go1` | Recorded Go1 measurements |
| Recompute Tables 2–5 and supplementary counts | `python reproduce.py` | Eight CSV tables |
| Check the decision path of each main request | `python replay.py` | Algorithm seeds and recorded responses |
| Rejudge final measurements and test guards | `python -m unittest discover -s tests -v` | Final summaries and protocol fixtures |

Run from the repository root after installing requirements with Python 3.12. For predictable CPU use set `OPENBLAS_NUM_THREADS=1` before Python starts. Replay checks settings to absolute tolerance 1e-8. Numerical differences in optimization can change a later proposal. Replay stops comparing that trace if a different action appears. Never supply recorded feedback to an unrecorded action.

## Main experiment

Ten blocks × three bodies × three conditions × five methods. R is the reference, B the boundary and U the condition unresolved in development. U does not mean impossible. Body codes panda, dog and human refer to Panda, Go1 and OpenLoong. Each request allows up to 25 executions including the final trial. Algorithm seeds are distinct from physical schedules.

- `data/main.csv` stores one row per request. Methods 0–4 are default, fixed alternative, random search, fixed-budget search and EPT. Missing observations terminate a request and count as an unsuccessful outcome.
- `data/traces.jsonl` contains 450 ordered records. The checker compares each proposed action before returning its corresponding observation. It checks storage actions and final selections. Expect 438 complete paths and 12 paths ending at a missing observation. No final judge state is passed to the learner. The checker is a local regression test, not a process isolation boundary.
- `data/final.json` contains 438 terminal measurement summaries keyed by block, body, band and method. The independent verdict function in [the tests](../tests/test_protocol.py) applies the body-specific criteria to those summaries. Raw images and full trajectories are unnecessary for these checks.
- The main estimator resamples ten paired blocks 20,000 times with seed 41005. It enumerates 1,024 sign patterns and adjusts three tests using Holm's method. The fixed alternative is outside this testing family. Agreement in success counts does not establish statistical equivalence.

## Secondary analyses

| CSV | Unit and interpretation |
|---|---|
| ablations | 20 requests each. Codes 4–9 are full EPT, random probes, simplified competition, search to budget, omit confirmation and force reuse. |
| retrieval | 45 queries per condition. Three records per body each face five environments. Some retries share evidence. `learned` counts successful recovery by relearning. |
| solvers | Paired mean terminal costs and calls across ten blocks per task. EPTbo denotes EPT using BoTorch. Compare within each task only. |
| confirmation | 20 candidates per arm of the study. `win` counts successes across three retests. `wrong` flags any failure in a stored candidate's retests. |
| sequence | Ten five-request sequences per strategy. The library held at most one record here. |
| library | Ten three-query blocks per strategy. Charge prior acquisition once per block for each retaining strategy. `old` counts older-record recoveries and `strict` marks the stricter comparison. |
| transfer | Ten Panda requests per strategy. Direct reuse triggered protection. Warm and cold searches reached 10/10 with 111 and 110 calls. The warm start was engineered. |

## Try a different feedback function

Read [examples/learn.py](../examples/learn.py). The callback receives a phase and action and returns only permitted measurements. The [policy](../ept/policy.py) returns a decision and request log. Store only a returned store entry. On restart pass compatible entries to recall and obtain a fresh measurement. A default fallback does not certify that a task succeeded. Keep the final judge independent.

The reference port replaces the original experiment's process communication with callbacks. The historical simulation runner, model assets, physical safety layer and secondary experiment runners are outside this distribution. These materials reproduce decisions and numerical analyses from measured evidence. They cannot generate new MuJoCo episodes or evaluate counterfactual actions from old feedback. For physical conditions, sensors and judge criteria see the paper appendices. Do not connect the callbacks to hardware without an independent control and safety layer.
