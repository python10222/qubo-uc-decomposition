"""Summarize saved ten-unit measurements without invoking any solver."""
import json
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import t

from experiments.make_task4b_configs import CONFIG_DIR, INSTANCES, MULTIPLIERS, PENALTIES

ROOT = CONFIG_DIR.parents[1]
RESULTS = ROOT / "results/task4"
CELL = ["instance", "B", "penalty", "lambda2_multiplier"]
RUN = [*CELL, "solver", "seed", "pipeline"]
GROUP = ["B", "penalty", "lambda2_multiplier", "solver", "pipeline"]
METRICS = ["G_disc", "G_pen", "G_solv", "combined_gap", "energy_gap"]
LABELS = ["G_disc", "G_pen", "G_solv", "z_S − z_disc", "E_S − E_Q"]


def read_data():
    runs = pd.read_csv(RESULTS / "runs.csv", usecols=[
        *RUN, "N", *METRICS, "feasibility_rate", "no_feasible_sample", "z_disc",
    ]).query("N == 10")
    grounds = pd.read_csv(RESULTS / "ground_states.csv", usecols=[
        *CELL, "N", "status", "gap", "feasible",
    ]).query("N == 10").copy()
    if runs.duplicated(RUN).any() or grounds.duplicated(CELL).any():
        raise ValueError("Duplicate run or ground-state key")
    proven = grounds.status.eq("optimal") & grounds.gap.eq(0)
    grounds["verdict"] = "unproven"
    for feasible, verdict in [(True, "feasible"), (False, "infeasible")]:
        grounds.loc[proven & grounds.feasible.eq(feasible), "verdict"] = verdict
    runs = runs.merge(grounds[CELL + ["verdict"]], on=CELL, how="left", validate="many_to_one")
    if runs.verdict.isna().any():
        raise ValueError("Missing ground-state record for a saved run")
    runs.loc[runs.verdict.ne("feasible"), ["G_pen", "G_solv"]] = np.nan
    return runs, grounds


def config_status(runs, grounds):
    saved = set(runs[RUN].itertuples(index=False, name=None))
    ground_keys = set(grounds[CELL].itertuples(index=False, name=None))
    status = {}
    for path in sorted(CONFIG_DIR.glob("*.json")):
        c = json.loads(path.read_text())
        cells = set(product(c["instances"], c["B"], c["penalty_types"], c["lambda2_multipliers"]))
        expected = {(*cell, solver, seed, pipeline) for cell in cells for solver in c["solvers"]
                    for seed, pipeline in product(c["seeds"][solver], c["pipelines"])}
        status[path.name] = expected <= saved and cells <= ground_keys
    return status


def fmt(value):
    return "" if pd.isna(value) else f"{value:.7g}"


def interval(series):
    values = series.dropna()
    n = len(values)
    mean = values.mean()
    bounds = ""
    if n > 1:
        radius = t.ppf(0.975, n - 1) * values.sem()
        bounds = f"[{fmt(mean - radius)}, {fmt(mean + radius)}]"
    return [fmt(mean), bounds, n]


def table(headers, rows):
    def line(row):
        return "| " + " | ".join(map(str, row)) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, rows)])


def percentage_rows(runs, grounds):
    for depth, penalty in product(range(2, 7), PENALTIES):
        arm = grounds[(grounds.B == depth) & (grounds.penalty == penalty)]
        qualifying = [m for m in MULTIPLIERS if set(INSTANCES) <= set(
            arm.loc[(arm.lambda2_multiplier == m) & arm.verdict.eq("feasible"), "instance"])]
        if not qualifying:
            yield [depth, penalty, "None established", "", "", "", "", "", ""]
            continue
        mult = min(qualifying)
        rows = runs[(runs.B == depth) & (runs.penalty == penalty) &
                    (runs.lambda2_multiplier == mult) & runs.instance.isin(INSTANCES)]
        if rows.empty:
            yield [depth, penalty, mult, "", "", "", "", "", ""]
        instances = rows.drop_duplicates("instance")
        fixed = instances[["G_disc", "G_pen"]].div(instances.z_disc, axis=0).mean() * 100
        for (solver, pipeline), group in rows.groupby(["solver", "pipeline"]):
            solver_pct = (100 * group.G_solv / group.z_disc).groupby(group.instance).mean()
            yield [depth, penalty, mult, solver, pipeline, *map(fmt, fixed),
                   fmt(solver_pct.mean()), solver_pct.count()]


def main():
    runs, grounds = read_data()
    status = config_status(runs, grounds)
    complete = [f"`{name}`" for name, done in status.items() if done]
    sections = ["# Task 4b reduced grid", "## Config status",
                f"{len(complete)} of {len(status)} configs complete. "
                "Completion requires a saved exact-solve record and every requested seed and pipeline. "
                "Smoke-test rows count toward completion.",
                ", ".join(complete) if complete else "No complete configs yet.",
                "## Gaps as a percentage of z_disc",
                "Each row uses the smallest multiplier with a proven feasible ground state for all five "
                "instances. G_disc and G_pen use one percentage per measured instance across solvers. "
                "For G_solv, each seed’s gap is divided by its instance’s z_disc. These percentages "
                "are averaged within instance, then across the instances with a defined value. "
                "The last column gives their count.",
                table(["B", "Penalty", "Multiplier", "Solver", "Pipeline", "G_disc (%)", "G_pen (%)",
                       "G_solv (%)", "Instances with G_solv"], percentage_rows(runs, grounds)),
                "## Ten-unit results",
                "Ground-state counts cover distinct instances with saved runs in each row. "
                "An exact solve without a proof counts as unproven. G_disc and G_pen use one "
                "observation per instance. Solver-dependent gaps use one observation per defined "
                "instance–seed pair. The intervals are two-sided 95% Student t intervals at the "
                "stated observation level. A singleton has a mean and a blank interval. "
                "Feasibility rate is the mean fraction of feasible samples per seed. "
                "The last column counts instance–seed pairs with no feasible sample."]
    headers = ["B", "Penalty", "Multiplier", "Solver", "Pipeline", "Feasible", "Infeasible", "Unproven"]
    for label in LABELS:
        headers.extend([label + " mean", "95% CI", "n"])
    rows = []
    for key, group in runs.groupby(GROUP, sort=True):
        instances = group.drop_duplicates("instance")
        row = [*key, *(int(instances.verdict.eq(v).sum()) for v in ("feasible", "infeasible", "unproven"))]
        for metric in METRICS:
            observations = instances if metric in ("G_disc", "G_pen") else group
            row.extend(interval(observations[metric]))
        rows.append([*row, fmt(group.feasibility_rate.mean()), int(group.no_feasible_sample.sum())])
    sections.append(table(headers + ["Mean feasibility rate", "Seeds with no feasible sample"], rows))
    path = ROOT / "reports/task4b.md"
    tmp = path.with_suffix(".md.tmp")
    tmp.write_text("\n\n".join(sections) + "\n")
    tmp.replace(path)


if __name__ == "__main__":
    main()
