import pytest

from core.validator import load_csv, missing_columns, parse_budget, validate_records


def row(**over):
    base = dict(id="X1", name="Fix", severity="7.5", asset_importance="4",
                cost="10", risk_reduction="20")
    base.update(over)
    return base


def reasons_for(**over):
    report = validate_records([row(**over)])
    assert len(report.valid) == 0 and len(report.rejected) == 1
    return " | ".join(report.rejected[0].reasons)


def test_valid_row_accepted():
    report = validate_records([row()])
    assert len(report.valid) == 1 and not report.rejected
    v = report.valid[0]
    assert (v.cost, v.asset_importance, v.severity) == (10, 4, 7.5)


def test_empty_input_is_not_an_error():
    report = validate_records([])
    assert report.valid == [] and report.rejected == []


@pytest.mark.parametrize("field", ["id", "name", "severity", "asset_importance", "cost", "risk_reduction"])
def test_missing_or_blank_field_rejected(field):
    assert field in reasons_for(**{field: "  "})


def test_negative_cost_rejected():
    assert "cost" in reasons_for(cost="-1")


def test_fractional_cost_rejected_but_3_0_accepted():
    assert "cost" in reasons_for(cost="3.5")
    assert len(validate_records([row(cost="3.0")]).valid) == 1


def test_non_numeric_values_rejected():
    assert "cost" in reasons_for(cost="abc")
    assert "risk_reduction" in reasons_for(risk_reduction="lots")
    assert "severity" in reasons_for(severity="nan")


def test_negative_risk_reduction_rejected():
    assert "risk_reduction" in reasons_for(risk_reduction="-2")


@pytest.mark.parametrize("sev", ["-0.1", "10.1"])
def test_severity_range(sev):
    assert "severity" in reasons_for(severity=sev)


@pytest.mark.parametrize("imp", ["0", "6", "2.5"])
def test_importance_range(imp):
    assert "asset_importance" in reasons_for(asset_importance=imp)


def test_duplicate_id_rejected_first_wins():
    report = validate_records([row(), row(name="Other")])
    assert len(report.valid) == 1 and len(report.rejected) == 1
    assert "duplicate" in report.rejected[0].reasons[0]


def test_multiple_reasons_reported():
    report = validate_records([row(cost="-1", severity="99")])
    assert len(report.rejected[0].reasons) == 2


@pytest.mark.parametrize("val,expected", [(0, 0), (50, 50), ("50", 50), (50.0, 50)])
def test_budget_ok(val, expected):
    assert parse_budget(val) == expected


@pytest.mark.parametrize("val", [-1, 2.5, "abc", None, True])
def test_budget_bad(val):
    with pytest.raises(ValueError):
        parse_budget(val)


def test_load_csv_edge_files():
    recs, cols = load_csv("data/edge_cases/empty.csv")
    assert recs == [] and missing_columns(cols) == []
    recs, cols = load_csv("data/edge_cases/invalid_rows.csv")
    report = validate_records(recs)
    assert len(report.valid) == 3 and len(report.rejected) == 9


def test_missing_columns_detected():
    assert missing_columns(["id", "name"]) == ["severity", "asset_importance", "cost", "risk_reduction"]