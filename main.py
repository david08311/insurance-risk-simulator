"""Run from the VS Code terminal with python main.py."""
import csv
from pathlib import Path

from src.excel_report import write_report
from src.risk_metrics import convergence, validate
from src.stress_testing import run_scenarios
from src.visualization import plot_reports

ROOT = Path(__file__).resolve().parent


def read_assumptions(path):
    types = {"policies": int, "frequency": float, "mean": float, "sd": float, "years": int, "seed": int}
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = [row for row in csv.reader(file) if row]
    if len(rows) != 2 or sorted(rows[0]) != sorted(types) or len(rows[1]) != len(types):
        raise ValueError("Use one header and one row with policies, frequency, mean, sd, years and seed.")
    config = {}
    header, values = rows
    for field, value in zip(header, values):
        try:
            config[field] = types[field](value)
        except ValueError as error:
            raise ValueError(f"Invalid value for {field}: {value!r}") from error
    if config["years"] > 1_048_571:
        raise ValueError("Excel can hold at most 1,048,571 trials below the report header.")
    return config


def main():
    config = read_assumptions(ROOT / "data/assumptions.csv")
    data, results = run_scenarios(config)
    base = data["Base Case"].to_numpy()
    validation = validate(base, config)
    samples = convergence(base)
    outputs = ROOT / "outputs"
    charts = ROOT / "charts"
    for folder in (outputs, charts):
        folder.mkdir(exist_ok=True)

    metrics = results.loc[0, "Expected loss":"Illustrative capital"].rename("CAD")
    metrics.to_csv(outputs / "risk_summary.csv", index_label="Metric")
    results.to_csv(outputs / "stress_test_results.csv", index=False, na_rep="n.a.")
    validation.fillna({"Relative gap": "n.a."}).to_csv(outputs / "validation_results.csv", index=False)
    samples.to_csv(outputs / "convergence.csv", index=False)
    plot_reports(base, results, charts)
    write_report(outputs / "insurance_risk_dashboard.xlsx", charts, config, data, results, validation, samples)
    print("Hypothetical annual claims (CAD)")
    print(results[["Scenario", "Expected loss", "99% VaR", "99% ES", "Illustrative capital"]]
          .to_string(index=False, float_format="{:,.2f}".format))
    print(f"Reports saved in {outputs} and {charts}")


if __name__ == "__main__":
    main()
