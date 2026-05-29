#!/usr/bin/env python3
"""Plot secret key rate vs distance for the CV-QKD link simulator.

Usage:
    python examples/skr_vs_distance.py [--save out.png]

Output: per-distance asymptotic and finite-size SKR (in bps at the
configured repetition rate) printed to stdout, plus a matplotlib plot
saved to disk if --save is provided.
"""

from __future__ import annotations
import argparse
import sys

sys.path.insert(0, ".")

from sim.cvqkd_link import evaluate_link


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max-km", type=float, default=80.0)
    p.add_argument("--step-km", type=float, default=5.0)
    p.add_argument("--xi", type=float, default=0.02)
    p.add_argument("--N", type=int, default=10 ** 9)
    p.add_argument("--rep-mhz", type=float, default=100.0)
    p.add_argument("--save", type=str, default=None,
                   help="Save the plot to this path (PNG, SVG, etc.)")
    args = p.parse_args()

    distances = [args.step_km * i
                 for i in range(int(args.max_km / args.step_km) + 1)]

    print(f"{'L (km)':>8} {'loss (dB)':>10} {'T':>10}"
          f" {'K_asy (bps)':>16} {'K_FS (bps)':>16}")
    print("-" * 70)

    asy_pts = []
    fs_pts = []
    for L in distances:
        r = evaluate_link(
            length_km=L,
            excess_noise_snu=args.xi,
            N=args.N,
            rep_rate_hz=args.rep_mhz * 1e6,
        )
        print(f"{L:>8.1f} {r['loss_db']:>10.2f} {r['transmittance']:>10.4f}"
              f" {r['asymptotic_skr_bps']:>16.2e}"
              f" {r['finite_size_skr_bps']:>16.2e}")
        asy_pts.append(r["asymptotic_skr_bps"])
        fs_pts.append(r["finite_size_skr_bps"])

    if args.save:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib not installed; skipping plot.", file=sys.stderr)
            return

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(distances, asy_pts, label="Asymptotic", linewidth=2)
        ax.plot(distances, fs_pts, label=f"Finite-size (N=10^{int(__import__('math').log10(args.N))})",
                linewidth=2, linestyle="--")
        ax.set_xlabel("Fibre length (km)")
        ax.set_ylabel("Secret key rate (bps)")
        ax.set_yscale("symlog", linthresh=1.0)
        ax.set_title(
            f"CV-QKD secret key rate vs distance\n"
            f"xi = {args.xi} SNU, rep rate = {args.rep_mhz} MHz"
        )
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(args.save, dpi=150)
        print(f"\nPlot saved to {args.save}")


if __name__ == "__main__":
    main()
