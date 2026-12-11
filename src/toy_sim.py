"""Toy draft and verify rollout loop on synthetic driving data (stdlib only).

This is a toy illustration on synthetic data, not a driving simulator.
Inspired by Venkataramanan et al., Scalable Rollout Generation for Generative
Driving Simulators (arXiv:2612.13933). That paper renders speculated future
states in parallel with the planner and uses a verifier with an acceptance
threshold to keep or discard them. Every design choice below (unicycle ego,
plan horizon, noise levels, time costs, the distance, the thresholds) is this
toy's own and is not taken from the paper.
"""

import math
import random

DT = 0.5        # seconds per simulation step
HORIZON = 4     # commands produced per planner call
LAG = 0.5       # fraction of the gap to the intent closed per planned step
SIGMA_V = 0.3   # per-call speed offset of the sampled planner (m/s)
SIGMA_W = 0.02  # per-call yaw-rate offset of the sampled planner (rad/s)
LEVER = 2.0     # toy metres charged per radian of heading error


def new_intent(rng):
    """Draw a driving intent: target speed (m/s) and target yaw rate (rad/s)."""
    return (rng.uniform(5.0, 15.0), rng.uniform(-0.15, 0.15))


def plan(last_cmd, intent, rng):
    """Toy sampled planner.

    Starts from the last executed command, eases toward the intent, and adds a
    per-call offset plus small per-step noise, like sampling a stochastic
    policy. Returns HORIZON (speed, yaw_rate) commands.
    """
    v, w = last_cmd
    dv = rng.gauss(0.0, SIGMA_V)
    dw = rng.gauss(0.0, SIGMA_W)
    cmds = []
    for _ in range(HORIZON):
        v += LAG * (intent[0] - v)
        w += LAG * (intent[1] - w)
        cmds.append((v + dv + rng.gauss(0.0, 0.5 * SIGMA_V),
                     w + dw + rng.gauss(0.0, 0.5 * SIGMA_W)))
    return cmds


def step(pose, cmd):
    """Advance a (x, y, heading) pose by one step of a (speed, yaw_rate) command."""
    x, y, h = pose
    v, w = cmd
    hm = h + 0.5 * w * DT  # midpoint heading
    return (x + v * math.cos(hm) * DT, y + v * math.sin(hm) * DT, h + w * DT)


def pose_distance(a, b):
    """Toy verifier distance: position error plus LEVER times heading error."""
    dh = (a[2] - b[2] + math.pi) % (2.0 * math.pi) - math.pi
    return math.hypot(a[0] - b[0], a[1] - b[1]) + LEVER * abs(dh)


def rollout(n_steps, event_rate, rng):
    """Run one synthetic rollout.

    Returns a list of (d, event) per step. d is the verifier distance between
    the drafted next pose (second step of the previous plan) and the realized
    next pose (first step of the new plan), or None on the first step where
    no previous plan exists. event marks steps where the intent changed.
    """
    pose = (0.0, 0.0, 0.0)
    intent = new_intent(rng)
    last_cmd = (intent[0], 0.0)
    prev_plan = None
    out = []
    for _ in range(n_steps):
        event = rng.random() < event_rate
        if event:
            intent = new_intent(rng)
        cmds = plan(last_cmd, intent, rng)
        realized = step(pose, cmds[0])
        if prev_plan is None:
            d = None
        else:
            drafted = step(pose, prev_plan[1])  # known before this plan finishes
            d = pose_distance(drafted, realized)
        out.append((d, event))
        pose, last_cmd, prev_plan = realized, cmds[0], cmds
    return out


def collect(event_rate, n_rollouts, n_steps, seed):
    """Run many rollouts with a fixed seed and pool their (d, event) samples."""
    rng = random.Random(seed)
    samples = []
    for _ in range(n_rollouts):
        samples.extend(rollout(n_steps, event_rate, rng))
    return samples


def score(samples, tau, plan_cost, render_cost):
    """Toy timing and fidelity for one acceptance threshold tau.

    Accepted draft: the frame was rendered while the planner ran, so the step
    costs max(plan, render) and the served frame carries pose error d.
    Rejected draft: the verifier compares poses once the plan exists, then
    the frame is rendered again from the realized pose, so the step costs
    plan + render (same as the sequential loop) and uses two renders.
    The toy ignores verifier cost and GPU contention from discarded renders.
    """
    seq = plan_cost + render_cost
    lat = 0.0
    err = 0.0
    renders = 0
    counts = {True: [0, 0], False: [0, 0]}  # event flag -> [drafted, accepted]
    for d, event in samples:
        if d is None:
            lat += seq
            renders += 1
            continue
        counts[event][0] += 1
        if d <= tau:
            counts[event][1] += 1
            lat += max(plan_cost, render_cost)
            err += d
            renders += 1
        else:
            lat += seq
            renders += 2
    n = len(samples)
    drafted = counts[True][0] + counts[False][0]
    accepted = counts[True][1] + counts[False][1]

    def frac(c):
        return c[1] / c[0] if c[0] else 0.0

    return {
        "accept": accepted / drafted if drafted else 0.0,
        "accept_event": frac(counts[True]),
        "accept_other": frac(counts[False]),
        "latency_ratio": lat / (n * seq),
        "served_err": err / n,
        "renders_per_step": renders / n,
    }
