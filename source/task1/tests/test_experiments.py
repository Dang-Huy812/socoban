"""Unit tests for benchmark plotting and heuristic verification scripts."""

from pathlib import Path

from experiments.plots import plot_benchmarks
from experiments.verify_heuristic import MAPS_DIR, verify_map


def test_plot_benchmarks_creates_pngs(tmp_path):
    csv_path = tmp_path / "bench.csv"
    csv_path.write_text(
        "map,algorithm,runs,avg_seconds,avg_peak_kb,avg_generated,avg_expanded,cost,actions\n"
        "easy_map.txt,UCS,3,0.0002,5.0,13.0,6.0,3,3\n"
        "easy_map.txt,A*,3,0.0004,17.0,10.0,5.0,3,3\n"
        "example_map.txt,UCS,3,15.6,247097.0,1308059.0,485176.0,34,34\n"
        "example_map.txt,A*,3,2.8,3889.0,17700.0,6617.0,34,34\n",
        encoding="utf-8",
    )
    outputs = plot_benchmarks(csv_path=csv_path, out_dir=tmp_path / "out")
    assert len(outputs) == 2
    for path in outputs:
        assert Path(path).exists()
        assert Path(path).stat().st_size > 1000


def test_verify_map_exhaustive_on_easy_map():
    result = verify_map(MAPS_DIR / "easy_map.txt", exhaustive_threshold=5000)
    assert result["mode"] == "exhaustive"
    assert result["states"] == 45
    assert result["edges"] == 110
    assert result["admissible_violations"] == 0
    assert result["consistency_violations"] == 0
    assert 0.0 < result["h_over_h_star_mean"] <= 1.0
    assert result["h_over_h_star_max"] <= 1.0


def test_verify_map_sampled_mode():
    result = verify_map(
        MAPS_DIR / "heuristic_map.txt",
        exhaustive_threshold=20,
        sample_limit=60,
        admissibility_sample_limit=20,
        ucs_max_nodes=5000,
        ucs_time_limit=0.5,
        seed=42,
    )
    assert result["mode"] == "sampled"
    assert result["states"] == 60
    assert result["edges"] > 0
    assert result["admissible_violations"] == 0
    assert result["consistency_violations"] == 0
    assert result["h_over_h_star_max"] is None or result["h_over_h_star_max"] <= 1.0
