"""reachcheck - which groups is a prevention program under-reaching?

Input: a CSV file with one row per group and three columns:

    group,eligible,served

'eligible' is the number of people in the group the program is meant to reach;
'served' is the number it actually reached. The tool reports the reach rate for
each group with a 95% Wilson confidence interval, compares it with the reach of
everyone else, and flags groups reached at a clearly lower rate.

    reachcheck groups.csv
    reachcheck groups.csv --min-cell 11 --format markdown

Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys

__version__ = "0.1.0"
Z = 1.959963984540054  # 95%


def wilson(k, n, z=Z):
    """Wilson score interval for a proportion k/n."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def two_proportion_p(k1, n1, k2, n2):
    """Two-sided p-value for a difference between two proportions (normal approximation)."""
    if n1 <= 0 or n2 <= 0:
        return 1.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (k1 / n1 - k2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def read_groups(path, group="group", eligible="eligible", served="served"):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line, r in enumerate(csv.DictReader(f), start=2):
            try:
                e, s = int(r[eligible]), int(r[served])
            except (KeyError, ValueError) as exc:
                raise ValueError(f"line {line}: need integer '{eligible}' and '{served}' columns") from exc
            if e < 0 or s < 0 or s > e:
                raise ValueError(f"line {line}: served must be between 0 and eligible")
            rows.append((r[group], e, s))
    if not rows:
        raise ValueError("no groups found")
    return rows


def analyse(groups, min_cell=11, ratio_flag=0.8, alpha=0.05):
    """groups: list of (name, eligible, served). Returns a report dict.

    A group is flagged 'under-reached' when its reach is below `ratio_flag`
    times the reach of all other groups combined AND the difference is
    statistically clear (p < alpha, Bonferroni-corrected for the number of groups).
    Groups with fewer than `min_cell` eligible people are not tested, and
    their counts are suppressed in the output.
    """
    tot_e = sum(e for _, e, _ in groups)
    tot_s = sum(s for _, _, s in groups)
    tested = [g for g in groups if g[1] >= min_cell]
    alpha_adj = alpha / max(1, len(tested))
    out = []
    for name, e, s in groups:
        small = e < min_cell
        rest_e, rest_s = tot_e - e, tot_s - s
        row = {"group": name, "small": small}
        if small:
            row.update(eligible=None, served=None, reach=None, low=None, high=None,
                       ratio=None, p=None, status="too few to report")
        else:
            lo, hi = wilson(s, e)
            rate = s / e
            rest = rest_s / rest_e if rest_e else None
            ratio = (rate / rest) if rest else None
            p = two_proportion_p(s, e, rest_s, rest_e) if rest_e else None
            if ratio is not None and ratio < ratio_flag and p is not None and p < alpha_adj:
                status = "under-reached"
            elif ratio is not None and ratio < ratio_flag:
                status = "lower, not clear"
            else:
                status = "ok"
            row.update(eligible=e, served=s, reach=rate, low=lo, high=hi, ratio=ratio, p=p, status=status)
            row["gap_people"] = max(0, round(rest * e - s)) if rest else 0
        out.append(row)
    return {"overall": {"eligible": tot_e, "served": tot_s, "reach": tot_s / tot_e if tot_e else 0.0},
            "min_cell": min_cell, "ratio_flag": ratio_flag, "alpha": alpha, "groups": out}


def _pct(x):
    return "" if x is None else f"{100 * x:.1f}%"


def format_text(rep, markdown=False):
    o = rep["overall"]
    head = ["Group", "Eligible", "Served", "Reach", "95% CI", "Vs. others", "Status", "People short"]
    rows = []
    for g in rep["groups"]:
        if g["small"]:
            rows.append([g["group"], "<%d" % rep["min_cell"], "", "", "", "", g["status"], ""])
        else:
            rows.append([g["group"], str(g["eligible"]), str(g["served"]), _pct(g["reach"]),
                         f"{_pct(g['low'])} to {_pct(g['high'])}",
                         "" if g["ratio"] is None else f"{g['ratio']:.2f}x", g["status"],
                         str(g["gap_people"]) if g["status"] != "ok" else ""])
    lines = [f"Overall reach: {o['served']} of {o['eligible']} ({_pct(o['reach'])})", ""]
    if markdown:
        lines.append("| " + " | ".join(head) + " |")
        lines.append("|" + "---|" * len(head))
        lines += ["| " + " | ".join(r) + " |" for r in rows]
    else:
        widths = [max(len(head[i]), *(len(r[i]) for r in rows)) + 2 for i in range(len(head))]
        lines.append("".join(h.ljust(w) for h, w in zip(head, widths)))
        lines += ["".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    flagged = [g["group"] for g in rep["groups"] if g["status"] == "under-reached"]
    lines += ["", ("Under-reached: " + ", ".join(flagged)) if flagged else "No group is clearly under-reached.",
              f"'Vs. others' is the group's reach divided by the reach of all other groups. "
              f"A group is flagged below {rep['ratio_flag']:.2f}x when the difference is statistically clear. "
              f"'People short' is how many more people the group would have had served at the others' rate."]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reachcheck", description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("data", help="CSV with group, eligible and served columns")
    ap.add_argument("--group", default="group"); ap.add_argument("--eligible", default="eligible")
    ap.add_argument("--served", default="served")
    ap.add_argument("--min-cell", type=int, default=11, help="smallest group size reported (default 11)")
    ap.add_argument("--ratio", type=float, default=0.8, help="flag below this ratio to other groups (default 0.8)")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    a = ap.parse_args(argv)
    try:
        rep = analyse(read_groups(a.data, a.group, a.eligible, a.served), a.min_cell, a.ratio, a.alpha)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2) if a.format == "json" else format_text(rep, a.format == "markdown"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
