"""Toy sweep of a verifier acceptance threshold in a draft and verify rollout loop.

Toy illustration on synthetic data only. Inspired by Venkataramanan et al.,
Scalable Rollout Generation for Generative Driving Simulators (arXiv:2612.13933).
It does not reproduce or test any result from that paper.

Run from the repo root:  python3 src/run_demo.py
Needs only the Python standard library. If matplotlib is installed it draws
the figure, otherwise src/png_plot.py draws the same figure without it.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import png_plot  # noqa: E402
import toy_sim  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(ROOT, "results")

# Toy settings. All of these are this demo's own choices.
SCENES = [("calm", 0.02, 11), ("moderate", 0.10, 12), ("busy", 0.30, 13)]
TAUS = [round(0.05 * i, 2) for i in range(21)]  # thresholds in toy metres
TAU_REF = 0.30
N_ROLLOUTS = 300
N_STEPS = 40
PLAN_COST = 0.6    # planner time per step, toy units
RENDER_COST = 1.0  # render time per step, toy units
TITLE = "Toy draft-and-verify rollouts (synthetic data)"


def build_panels(curves):
    """Turn sweep results into plain panel descriptions used by both plotters."""
    lat_series, err_series = [], []
    for name, rate, sweep in curves:
        label = "event rate %.2f (%s)" % (rate, name)
        lat_series.append((label, TAUS, [s["latency_ratio"] for s in sweep]))
        err_series.append((label, TAUS, [s["served_err"] for s in sweep]))
    err_max = max(max(ys) for _, _, ys in err_series)
    return [
        {"title": "(a) step latency vs threshold",
         "xlabel": "acceptance threshold tau (toy m)",
         "ylabel": "mean step latency / sequential",
         "series": lat_series, "hline": 1.0,
         "xlim": (0.0, TAUS[-1]), "ylim": (0.45, 1.05)},
        {"title": "(b) pose error of served frames",
         "xlabel": "acceptance threshold tau (toy m)",
         "ylabel": "mean served pose error (toy m)",
         "series": err_series, "hline": None,
         "xlim": (0.0, TAUS[-1]), "ylim": (0.0, max(0.01, 1.1 * err_max))},
    ]


def draw_with_matplotlib(panels, path):
    """Draw the figure with matplotlib (Agg). Returns False if that fails."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False
    try:
        styles = [("-", "o", "black"), ("--", "s", "white"), (":", "^", "black")]
        fig, axes = plt.subplots(1, 2, figsize=(7.5, 5.0), dpi=120)
        for ax, panel in zip(axes, panels):
            for (label, xs, ys), (ls, mk, face) in zip(panel["series"], styles):
                ax.plot(xs, ys, color="black", linestyle=ls, marker=mk,
                        markersize=4, markerfacecolor=face, label=label)
            if panel["hline"] is not None:
                ax.axhline(panel["hline"], color="gray", linewidth=0.8,
                           linestyle="-.")
            ax.set_xlim(*panel["xlim"])
            ax.set_ylim(*panel["ylim"])
            ax.set_xlabel(panel["xlabel"], fontsize=8)
            ax.set_ylabel(panel["ylabel"], fontsize=8)
            ax.set_title(panel["title"], fontsize=9)
            ax.tick_params(labelsize=7)
        axes[0].legend(fontsize=7, loc="lower left")
        fig.suptitle(TITLE, fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        fig.savefig(path, dpi=120)
        plt.close(fig)
        return True
    except Exception as exc:
        print("matplotlib could not draw the figure (%s), using built-in writer" % exc)
        return False


def main():
    """Run the sweep, print a summary, write results.json and figure.png."""
    t0 = time.time()
    os.makedirs(RES_DIR, exist_ok=True)
    print("Toy draft and verify rollout loop on synthetic data")
    print("%d rollouts x %d steps per scene type. plan cost %.1f, render cost %.1f"
          " (toy units). sequential step = %.1f"
          % (N_ROLLOUTS, N_STEPS, PLAN_COST, RENDER_COST, PLAN_COST + RENDER_COST))
    print("Numbers below use threshold tau = %.2f toy m" % TAU_REF)

    results = {"tau_ref": TAU_REF}
    curves = []
    for name, rate, seed in SCENES:
        samples = toy_sim.collect(rate, N_ROLLOUTS, N_STEPS, seed)
        sweep = [toy_sim.score(samples, tau, PLAN_COST, RENDER_COST) for tau in TAUS]
        ref = toy_sim.score(samples, TAU_REF, PLAN_COST, RENDER_COST)
        curves.append((name, rate, sweep))
        results["acc_" + name] = round(ref["accept"], 4)
        results["lat_" + name] = round(ref["latency_ratio"], 4)
        results["err_" + name] = round(ref["served_err"], 4)
        if name == "busy":
            results["renders_busy"] = round(ref["renders_per_step"], 4)
        print("  %-8s (event rate %.2f): accept %.2f (event steps %.2f, other steps"
              " %.2f), latency %.3f of sequential, served pose error %.3f toy m,"
              " renders per step %.2f"
              % (name, rate, ref["accept"], ref["accept_event"],
                 ref["accept_other"], ref["latency_ratio"], ref["served_err"],
                 ref["renders_per_step"]))
    results["steps_per_scene"] = N_ROLLOUTS * N_STEPS

    with open(os.path.join(RES_DIR, "results.json"), "w") as f:
        json.dump(results, f, indent=2)

    panels = build_panels(curves)
    fig_path = os.path.join(RES_DIR, "figure.png")
    if draw_with_matplotlib(panels, fig_path):
        backend = "matplotlib"
    else:
        png_plot.draw(panels, TITLE, fig_path)
        backend = "built-in PNG writer (matplotlib not available)"
    print("Figure drawn with %s" % backend)
    print("Wrote results/results.json and results/figure.png in %.1f s"
          % (time.time() - t0))


if __name__ == "__main__":
    main()
