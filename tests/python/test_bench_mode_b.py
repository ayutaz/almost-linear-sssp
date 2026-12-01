"""Mode B benchmark contracts; all fixture timings are SYNTHETIC, never measurements."""

from bench import plan

SETTINGS = (
    "q03-outer-forced-b64",
    "q03-both-forced-b64-l4",
    "q03-both-forced-b1024-l31",
    "q03-scaled-L3-L2",
)


def test_mode_b_default_plan_has_four_distinct_variants_per_input():
    jobs = plan.build_jobs("smoke", order_seed=1)
    mode_b = [j for j in jobs if j.algorithm == "paper-experimental"]
    assert mode_b, "Mode B must be in the default comparisons"
    groups = {}
    for job in mode_b:
        identity = tuple(v for k, v in job._asdict().items() if k != "params")
        groups.setdefault(identity, set()).add(job.params)
    expected = {f"setting={name},rng_seed=1" for name in SETTINGS}
    assert all(params == expected for params in groups.values())
    assert all(j.params == plan.NONE for j in jobs if j.algorithm != "paper-experimental")


def test_mode_b_parameter_identity_survives_summaries_fits_and_labels():
    import analyze_results as analysis
    import scaling_fit
    from bench_fixtures import synthetic_diag_record, synthetic_record

    records = []
    variants = [(name, 1) for name in SETTINGS] + [(SETTINGS[0], 19)]
    for index, (setting, rng_seed) in enumerate(variants, 1):
        for n in (1_000, 10_000, 100_000, 1_000_000):
            common = dict(
                algorithm="paper-experimental",
                mode="paper-experimental",
                n=n,
                m=2 * n,
                reachable=n,
                params={"setting": setting, "rng_seed": rng_seed},
            )
            times = dict(
                graph_gen=1000,
                preprocess=None,
                tree=None,
                verify=10,
                sssp=index * 2 * n,
                end_to_end=index * 2 * n,
            )
            fallback = {
                "count": 1,
                "records": [{"reason": "local: base case", "vertices": n // 4, "edges": n}],
                "vertices": n // 4,
                "edges": n,
            }
            records.append(synthetic_record(**common, times_ns=times, fallback=fallback))
            records.append(synthetic_diag_record(**common, times_ns=times, fallback=fallback))
    frame = analysis.to_frame(records)
    summary = analysis.timing_summary(frame)
    assert summary["params"].nunique() == len(variants)
    assert set(summary["samples"]) == {1}
    fb = analysis.fallback_table(frame)
    assert fb["params"].nunique() == len(variants)
    table, fitted = scaling_fit.fit_all(records, resamples=10, seed=1)
    measured = table[(table.quantity == "time.sssp") & (table.model == "m")]
    assert len(measured) == len(variants)
    assert set(measured.status) == {"ok"}
    assert sorted(measured.coefficient.round(6)) == list(range(1, len(variants) + 1))
    keys = [key[:-1] for key in fitted if key[-1] == "time.sssp"]
    assert len({scaling_fit._series_label(key) for key in keys}) == len(variants)
    assert len({analysis._label("paper-experimental", p) for p in measured.params}) == len(variants)
