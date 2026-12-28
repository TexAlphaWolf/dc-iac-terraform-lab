"""The measurement: detection accuracy, trap, and rendered outputs."""

from __future__ import annotations

from pathlib import Path

from tfaudit import measure


def test_detection() -> None:
    d = measure.detection()
    assert d["ok"] and d["detected"] == d["expected"] == 4
    assert d["precision"] == 1.0 and d["recall"] == 1.0


def test_trap() -> None:
    t = measure.trap()
    assert t["ok"] and t["passed"] == t["cases"] == 5


def test_measure_and_outputs(tmp_path: Path) -> None:
    data = measure.measure(tmp_path / "bench")
    assert data["tfaudit"] == "1.0.0"
    assert (tmp_path / "bench" / "plan.json").exists()
    head = measure.headline(data)
    assert "detection ok" in head and "trap 5/5" in head
    md = measure.to_markdown(data)
    assert "# Measurement" in md and "Detection" in md
    measure.write(data, tmp_path / "out")
    assert (tmp_path / "out" / "measure.json").exists()
    assert (tmp_path / "out" / "measure.png").stat().st_size > 5000


def test_write_no_figure(tmp_path: Path) -> None:
    measure.write(measure.measure(), tmp_path / "out", make_figure=False)
    assert not (tmp_path / "out" / "measure.png").exists()
