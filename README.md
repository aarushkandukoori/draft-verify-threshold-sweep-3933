# Acceptance Threshold Sweep for Draft and Verify Rollouts

A small toy that sweeps the verifier acceptance threshold in a draft and verify driving rollout loop and shows how step latency and the pose error of reused frames trade off as scenes get busier.

Inspired by Venkataramanan et al., Scalable Rollout Generation for Generative Driving Simulators (arXiv:2612.13933). This is a small toy illustration on synthetic data. It is not a reproduction of the paper,
it does not use the paper's data, and it says nothing about the paper's own results.

Project page: https://aarushkandukoori.github.io/draft-verify-threshold-sweep-3933/

## Run it

    pip install numpy matplotlib
    python3 src/run_demo.py

It generates its own synthetic data with fixed seeds, runs in under a minute, prints a summary and writes
`results/results.json` and `results/figure.png`. Two runs give identical numbers.

## What it showed (synthetic data, one toy setup)

| result | value |
|---|---|
| Reference acceptance threshold tau (toy m) | 0.3 |
| Acceptance rate, calm scenes (fraction of steps) | 0.8117 |
| Step latency, calm scenes (fraction of sequential) | 0.7032 |
| Served frame pose error, calm scenes (toy m) | 0.1167 |
| Acceptance rate, moderate scenes (fraction of steps) | 0.7609 |
| Step latency, moderate scenes (fraction of sequential) | 0.7218 |
| Served frame pose error, moderate scenes (toy m) | 0.1088 |
| Acceptance rate, busy scenes (fraction of steps) | 0.6333 |
| Step latency, busy scenes (fraction of sequential) | 0.7684 |
| Served frame pose error, busy scenes (toy m) | 0.0919 |
| Renders per step, busy scenes | 1.3575 |
| Simulated steps per scene type | 12000 |

- At threshold tau = 0.30 toy m, the toy loop kept 0.81 of drafted frames in calm scenes (event rate 0.02), 0.76 in moderate scenes (event rate 0.10) and 0.63 in busy scenes (event rate 0.30).
- Because fewer frames were kept, mean step latency rose from 0.703 of a sequential loop in calm scenes to 0.722 in moderate scenes and 0.768 in busy scenes.
- Steps where the driving intent changed were rarely accepted (0.14 to 0.16), while other steps were accepted at 0.82 to 0.83 in all three scene types. So most of the difference between scenes comes from how often events happen.
- The mean pose error carried by served frames was 0.117 toy m in calm scenes, 0.109 in moderate scenes and 0.092 in busy scenes, since busy scenes re-rendered more often.
- In busy scenes the loop needed 1.36 renders per step at this threshold, compared with 1.18 in calm scenes.

## Limits

- This is a toy illustration on synthetic data the code generates (a unicycle model, a simple sampled planner, toy time and distance units). It uses none of the paper's data or models.
- The run uses fixed seeds and one setting of plan and render costs (0.6 and 1.0 toy units), so the numbers show one small case and come with no error bars.
- It does not test, reproduce or compare against the paper's method or results. It only illustrates the idea of a latency and pose error trade-off in a simple loop.

## Proposal

A one-page proposal for a small follow-up project is in `docs/proposal.pdf`.

## License

MIT. Made by Aarush Kandukoori, Carnegie Mellon University. Contact: akanduko@andrew.cmu.edu
