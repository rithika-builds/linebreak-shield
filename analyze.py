"""Run the LINEBREAK SHIELD defensive option-suppression audit.

From the repository root: python analyze.py --data-dir data/matches
Only local data/matches/*/*_dynamic_events.csv files are read.
"""
from pathlib import Path
import argparse
import json
import math
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "output"
OUT.mkdir(parents=True, exist_ok=True)


def beta_cf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1e-300 if abs(d) < 1e-300 else d
    d, h = 1.0 / d, 1.0 / d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1e-300 if abs(d) < 1e-300 else d
        c = 1.0 + aa / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1e-300 if abs(d) < 1e-300 else d
        c = 1.0 + aa / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def beta_i(x, a, b):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    log_bt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    bt = math.exp(log_bt)
    if x < (a + 1) / (a + b + 2):
        return bt * beta_cf(a, b, x) / a
    return 1.0 - bt * beta_cf(b, a, 1 - x) / b


def t_two_sided(t_value, df):
    return beta_i(df / (df + t_value * t_value), df / 2.0, 0.5)


def make_design(frame, factors, numeric, levels):
    columns = [np.ones(len(frame))]
    names = ["intercept"]
    for col in numeric:
        columns.append(pd.to_numeric(frame[col], errors="coerce").to_numpy(float))
        names.append(col)
    for factor in factors:
        for level in levels[factor][1:]:
            columns.append(frame[factor].astype(str).eq(str(level)).to_numpy(float))
            names.append(f"{factor}_{level}")
    return np.column_stack(columns), names


def cluster_lpm(frame, outcome, factors, numeric, levels):
    x, names = make_design(frame, factors, numeric, levels)
    y = frame[outcome].to_numpy(float)
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    residual = y - x @ beta
    bread = np.linalg.pinv(x.T @ x)
    meat = np.zeros((x.shape[1], x.shape[1]))
    groups = frame.match_id.astype(str).to_numpy()
    unique_groups = np.unique(groups)
    for group in unique_groups:
        mask = groups == group
        score = x[mask].T @ residual[mask]
        meat += np.outer(score, score)
    n, rank, g = len(y), np.linalg.matrix_rank(x), len(unique_groups)
    correction = (g / (g - 1)) * ((n - 1) / (n - rank))
    cov = correction * bread @ meat @ bread
    df = g - 1
    # Student-t critical value for the two-sided 95% interval, by bisection.
    left, right = 0.0, 20.0
    for _ in range(80):
        middle = (left + right) / 2
        if t_two_sided(middle, df) > 0.05:
            left = middle
        else:
            right = middle
    critical = (left + right) / 2
    rows = []
    for i, term in enumerate(names):
        se = float(np.sqrt(max(cov[i, i], 0.0)))
        estimate = float(beta[i])
        p = t_two_sided(estimate / se, df) if se else np.nan
        rows.append({"term": term, "estimate_pp": 100 * estimate, "cluster_se_pp": 100 * se,
                     "ci_95_low_pp": 100 * (estimate - critical * se),
                     "ci_95_high_pp": 100 * (estimate + critical * se), "p_value": p,
                     "n": n, "match_clusters": g})
    return pd.DataFrame(rows)


def wilson(successes, total, z=1.96):
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return center - half, center + half


def grouped_rates(data, group, order):
    rows = []
    for label in order:
        part = data.loc[data[group].eq(label)]
        n = len(part)
        denied = int(part.option_not_attempted.sum())
        low, high = wilson(denied, n)
        rows.append({group: label, "unique_options": n, "not_attempted": denied,
                     "not_attempted_rate": denied / n, "wilson_95_low": low, "wilson_95_high": high})
    return pd.DataFrame(rows)


def svg_chart(phases, lines, path):
    width, height = 1120, 620
    x0, x1 = 260, 830
    scale = x1 - x0
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
              '<rect width="100%" height="100%" fill="#ffffff"/>',
              '<style>text{font-family:Arial,sans-serif;fill:#20334a}.title{font-size:24px;font-weight:bold}.sub{font-size:14px}.lab{font-size:16px}.small{font-size:13px}.axis{stroke:#9aa8b6;stroke-width:1}.bar{fill:#3478a6}.ci{stroke:#20334a;stroke-width:2}</style>',
              '<text x="36" y="38" class="title">When a tagged line-break option is engaged, is it attempted?</text>',
              '<text x="36" y="62" class="sub">Share recorded as not attempted, with descriptive 95% Wilson intervals. Labels are vendor annotations.</text>']
    for panel, label, data, ystart in [("A", "By defensive phase", phases, 115), ("B", "By threatened line", lines, 370)]:
        pieces.append(f'<text x="36" y="{ystart-18}" class="lab" font-weight="bold">{panel}. {label}</text>')
        for tick in [0, .25, .5, .75, 1.0]:
            xx = x0 + tick * scale
            pieces.append(f'<line x1="{xx}" y1="{ystart-4}" x2="{xx}" y2="{ystart+len(data)*45-9}" class="axis"/>')
            pieces.append(f'<text x="{xx}" y="{ystart+len(data)*45+12}" text-anchor="middle" class="small">{tick:.0%}</text>')
        for i, row in enumerate(data.to_dict("records")):
            yy = ystart + i * 45
            name = row.get("phase_group", row.get("affected_line_break"))
            name = {"mid_block":"Medium block", "low_block":"Low block", "high_block":"High block",
                    "other_transition":"Transition / chaotic", "first":"First line", "second_last":"Second-last line", "last":"Last line"}.get(name, name)
            rate, lo, hi = row["not_attempted_rate"], row["wilson_95_low"], row["wilson_95_high"]
            pieces.append(f'<text x="36" y="{yy+20}" class="lab">{name}</text>')
            pieces.append(f'<rect x="{x0}" y="{yy+5}" width="{scale*rate:.1f}" height="22" rx="3" class="bar"/>')
            pieces.append(f'<line x1="{x0+scale*lo:.1f}" y1="{yy+16}" x2="{x0+scale*hi:.1f}" y2="{yy+16}" class="ci"/>')
            pieces.append(f'<text x="{x1+20}" y="{yy+14}" class="small">{rate:.1%}  ({int(row["not_attempted"])}/{int(row["unique_options"])})</text>')
    pieces.append('<text x="36" y="610" class="small">Descriptive intervals do not account for clustering by match; adjusted comparisons are in the report.</text>')
    pieces.append('</svg>')
    path.write_text("\n".join(pieces), encoding="utf-8")


def main(data_dir):
    data_dir = Path(data_dir).resolve()
    paths = sorted(data_dir.glob("*/*_dynamic_events.csv"))
    if not paths:
        raise FileNotFoundError("No dynamic-event CSVs found under data/matches")
    frames = [pd.read_csv(p, low_memory=False) for p in paths]
    all_events = pd.concat(frames, ignore_index=True)
    raw_engagements = all_events.loc[
        all_events.event_type.eq("on_ball_engagement")
        & all_events.affected_line_breaking_passing_option_attempted.notna()
    ].copy()
    raw_engagements["match_id"] = raw_engagements.match_id.astype(str)
    raw_engagements["affected_line_breaking_passing_option_id"] = raw_engagements[
        "affected_line_breaking_passing_option_id"].astype("string")
    outcomes_per_option = raw_engagements.groupby(
        ["match_id", "affected_line_breaking_passing_option_id"]
    ).affected_line_breaking_passing_option_attempted.nunique()
    if outcomes_per_option.gt(1).any():
        raise ValueError("Repeated engagement records disagree on whether the option was attempted")
    # Repeated defender engagements can reference the same option. Keep the first recorded
    # engagement for each match-option so each threatened option contributes once.
    engagement = (raw_engagements.sort_values(["match_id", "frame_start", "event_id"])
                  .drop_duplicates(["match_id", "affected_line_breaking_passing_option_id"], keep="first")
                  .copy())
    # Convert vendor boolean-like 0/1 and bool fields explicitly.
    attempted = pd.to_numeric(engagement.affected_line_breaking_passing_option_attempted, errors="coerce")
    engagement["option_not_attempted"] = (attempted == 0).astype(int)
    engagement["simultaneous_pressure"] = pd.to_numeric(
        engagement.simultaneous_defensive_engagement_same_target, errors="coerce").fillna(0).astype(int)
    engagement["repeat_engagement"] = pd.to_numeric(
        engagement.consecutive_on_ball_engagements, errors="coerce").fillna(0).astype(int)
    engagement["goal_side"] = pd.to_numeric(engagement.goal_side_start, errors="coerce").fillna(0).astype(int)
    engagement["dangerous_option"] = pd.to_numeric(
        engagement.affected_line_breaking_passing_option_dangerous, errors="coerce").fillna(0).astype(int)
    engagement["log_xthreat"] = np.log1p(pd.to_numeric(
        engagement.affected_line_breaking_passing_option_xthreat, errors="coerce").clip(lower=0))
    engagement["phase_group"] = engagement.team_out_of_possession_phase_type.replace({
        "medium_block": "mid_block", "low_block": "low_block", "high_block": "high_block",
        "defending_transition": "other_transition", "defending_direct": "other_transition",
        "defending_quick_break": "other_transition", "defending_set_play": "other_transition",
        "chaotic": "other_transition", "disruption": "other_transition"})
    phase_order = ["high_block", "mid_block", "low_block", "other_transition"]
    line_order = ["first", "second_last", "last"]
    phases = grouped_rates(engagement, "phase_group", phase_order)
    lines = grouped_rates(engagement, "affected_line_break", line_order)
    phases.to_csv(OUT / "phase_denial_rates.csv", index=False)
    lines.to_csv(OUT / "line_denial_rates.csv", index=False)

    model_factors = ["match_id", "phase_group", "affected_line_break", "game_state", "period"]
    model_numeric = ["dangerous_option", "log_xthreat", "simultaneous_pressure", "repeat_engagement", "goal_side"]
    sample = engagement.dropna(subset=model_factors + model_numeric + ["option_not_attempted"]).copy()
    levels = {
        "match_id": sorted(sample.match_id.astype(str).unique()),
        "phase_group": ["high_block", "mid_block", "low_block", "other_transition"],
        "affected_line_break": ["first", "second_last", "last"],
        "game_state": sorted(sample.game_state.astype(str).unique()),
        "period": sorted(sample.period.astype(str).unique()),
    }
    coefficients = cluster_lpm(sample, "option_not_attempted", model_factors, model_numeric, levels)
    context_mask = coefficients.term.str.startswith(("phase_group_", "affected_line_break_"))
    context = coefficients.loc[context_mask].sort_values("p_value").copy()
    pvals = context.p_value.to_numpy()
    adjusted = np.empty(len(pvals), dtype=float)
    running = 0.0
    m = len(pvals)
    for rank, (idx, pval) in enumerate(zip(context.index, pvals)):
        running = max(running, min(1.0, (m - rank) * float(pval)))
        adjusted[rank] = running
    coefficients["holm_p_context"] = np.nan
    coefficients.loc[context.index, "holm_p_context"] = adjusted
    coefficients.to_csv(OUT / "adjusted_model_coefficients.csv", index=False)
    loo_rows = []
    key_terms = ["phase_group_other_transition", "affected_line_break_last"]
    for held_out in levels["match_id"]:
        train = sample.loc[sample.match_id.ne(held_out)]
        loo_fit = cluster_lpm(train, "option_not_attempted", model_factors, model_numeric, levels)
        for term in key_terms:
            result = loo_fit.loc[loo_fit.term.eq(term)]
            loo_rows.append({"held_out_match": held_out, "term": term,
                             "estimate_pp": float(result.estimate_pp.iloc[0]), "n": len(train)})
    pd.DataFrame(loo_rows).to_csv(OUT / "leave_one_match_out.csv", index=False)
    svg_chart(phases, lines, OUT / "linebreak_shield.svg")
    tracking_files = [(data_dir / p.parent.name / f"{p.parent.name}_tracking_extrapolated.jsonl")
                      for p in paths]
    present_tracking = [p for p in tracking_files if p.exists()]

    audit = {
        "matches": len(paths), "event_rows": len(all_events),
        "on_ball_engagement_rows": int(all_events.event_type.eq("on_ball_engagement").sum()),
        "raw_engagement_records_with_affected_option": len(raw_engagements),
        "unique_affected_options": len(engagement),
        "repeated_engagement_records_collapsed": len(raw_engagements) - len(engagement),
        "unique_first_engagement_events": int(engagement[["match_id", "event_id"]].drop_duplicates().shape[0]),
        "match_clusters": int(engagement.match_id.nunique()),
        "attempted": int((engagement.option_not_attempted == 0).sum()),
        "not_attempted": int(engagement.option_not_attempted.sum()),
        "not_attempted_rate": float(engagement.option_not_attempted.mean()),
        "analysis_complete_cases": len(sample),
        "tracking_files_present": len(present_tracking),
        "tracking_files_are_git_lfs_pointers": (
            all(p.read_text(encoding="utf-8").startswith("version https://git-lfs.github.com/spec/v1")
                for p in present_tracking) if present_tracking else None),
    }
    (OUT / "data_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    print("\nPhase rates\n", phases.to_string(index=False))
    print("\nLine rates\n", lines.to_string(index=False))
    print("\nAdjusted terms\n", coefficients.loc[context_mask].to_string(index=False))
    print(f"\nOutputs: {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit tagged line-break options under defensive engagement.")
    parser.add_argument("--data-dir", type=Path, default=Path.cwd() / "data" / "matches",
                        help="Folder containing one subfolder per match (default: ./data/matches)")
    args = parser.parse_args()
    main(args.data_dir)
