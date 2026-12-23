"""Export the Python results and a scenario lookup in Excel."""
import pandas as pd
import xlsxwriter

from .visualization import NAVY, TEAL


def write_report(path, charts, config, data, results, validation, convergence):
    with xlsxwriter.Workbook(path, {"constant_memory": True}) as book:
        def style(**options):
            return book.add_format({"font_name": "Helvetica Neue", "font_size": 10,
                                    "font_color": NAVY, "valign": "vcenter", **options})

        title = style(bold=True, font_size=14, bottom=1, bottom_color=TEAL)
        note = style(italic=True, font_color="#456477")
        header = style(bg_color=NAVY, font_color="white", align="center", bold=True, text_wrap=True)
        label = style()
        count = style(num_format="#,##0")
        money = style(num_format='"$"#,##0.00')
        number = style(num_format="#,##0.00")
        percent = style(num_format="0.00%")
        factor = style(num_format='0.00"x"')
        selector = style(bg_color="#FFF0C2", font_color="#164BBA", align="center", bold=True, border=3)
        kpi = style(bg_color="#E4F4F2", align="center", bold=True, num_format='"$"#,##0', font_size=15)

        def sheet(name, heading, widths):
            tab = book.add_worksheet(name)
            tab.hide_gridlines(2)
            tab.set_default_row(19)
            tab.set_column(0, 0, 2)
            tab.set_row(1, 28)
            for index, width in enumerate(widths, 1):
                tab.set_column(index, index, width)
                tab.write_blank(1, index, None, title)
            tab.write("B2", heading, title)
            tab.write("B3", name, note)
            tab.set_row(3, 7)
            tab.set_landscape()
            tab.fit_to_pages(1, 0)
            return tab

        def table(tab, frame, formats, start=4):
            tab.set_row(start, 33)
            tab.write_row(start, 1, frame.columns.tolist(), header)
            for row, record in enumerate(frame.itertuples(index=False, name=None), start + 1):
                for col, (value, fmt) in enumerate(zip(record, formats, strict=True), 1):
                    if pd.isna(value):
                        value = None if frame.columns[col - 1] == "Mean MCSE (CAD)" else "n.a."
                    tab.write(row, col, value, fmt)

        dash = sheet("Executive Dashboard", "Annual insurance losses (CAD)", [40] * 4)
        dash.set_tab_color(TEAL)
        dash.write("B5", "Select a hypothetical scenario", label)
        dash.set_row(4, 26)
        dash.write("C5", results.loc[0, "Scenario"], selector)
        dash.data_validation("C5", {"validate": "list", "source": results["Scenario"].tolist(),
                                    "ignore_blank": False, "error_message": "Choose a listed scenario."})
        dash.write("D5", "The selection updates the four figures below.", note)
        dash.set_row(6, 25)
        dash.write_row("B7", ["Expected annual loss", "99% VaR", "99% Expected Shortfall",
                               "Illustrative risk capital"], header)
        dash.set_row(7, 36)
        for col, (source, key) in enumerate([("E", "Expected loss"), ("G", "99% VaR"),
                                            ("I", "99% ES"), ("J", "Illustrative capital")], 1):
            formula = (f"""=IF($C$5="","Choose scenario",INDEX('Stress Testing'!${source}$6:${source}$10,"""
                       """MATCH($C$5,'Stress Testing'!$B$6:$B$10,0)))""")
            dash.write_formula(7, col, formula, kpi, results.loc[0, key])
        dash.write("B10", "Illustrative capital equals the average of the worst 1% of years less the overall mean.", note)
        dash.write("B11", "Charts show the base distribution and all five scenarios. Edit data/assumptions.csv and rerun Python to refresh.", note)
        for anchor, filename in [("B13", "loss_distribution.png"), ("D13", "stress_comparison.png")]:
            dash.insert_image(anchor, str(charts / filename), {"x_scale": 0.58, "y_scale": 0.58})
        dash.print_area("B2:E27")

        assumptions = sheet("Assumptions", "Hypothetical inputs for one year", [36, 20, 46])
        inputs = pd.DataFrame([
            ("Policies", config["policies"], "Policies exposed for the full year"),
            ("Frequency", config["frequency"], "Annual claims per policy"),
            ("Mean severity", config["mean"], "CAD per claim"),
            ("Severity standard deviation", config["sd"], "CAD per claim"),
            ("Years", config["years"], "Independent trials per scenario"),
            ("Seed", config["seed"], "Base random number stream"),
        ], columns=["Input", "Value", "Interpretation"])
        table(assumptions, inputs, [label, style(num_format="#,##0.00####"), label])
        assumptions.write("B12", "Expected claims per year", label)
        assumptions.write_formula("C12", "=C6*C7", number, config["policies"] * config["frequency"])
        assumptions.write("B14", "Change inputs in data/assumptions.csv and run main.py to regenerate all results.", note)

        summary = sheet("Simulation Summary", "Base case loss measures (CAD)", [34, 25, 53])
        metrics = results.loc[0, "Expected loss":"Illustrative capital"]
        definitions = ["Average annual claims cost", "Middle annual loss", "Spread around the mean",
                       "Smallest trial loss", "Largest trial loss", "95th percentile", "99th percentile",
                       "Average of the worst 5%", "Average of the worst 1%", "99% VaR less mean", "99% ES less mean"]
        overview = pd.DataFrame({"Metric": metrics.index, "Amount": metrics.values, "Meaning": definitions})
        table(summary, overview, [label, money, label])

        stress = sheet("Stress Testing", "Scenario results in CAD and changes from base", [32, 14, 14] + [20]*6 + [16, 16])
        columns = ["Scenario", "Frequency", "Severity", "Expected loss", "95% VaR", "99% VaR",
                   "95% ES", "99% ES", "Illustrative capital", "Loss change", "Capital change"]
        table(stress, results[columns], [label, factor, factor] + [money]*6 + [percent]*2)
        stress.freeze_panes(5, 2)
        stress.conditional_format("K6:L10", {"type": "2_color_scale", "min_color": "#FFFFFF", "max_color": "#FAC9C7"})
        stress.write("B12", "The severity multiplier scales the mean and standard deviation. Changes compare each result with the base case.", note)

        checks = sheet("Model Validation", "Base case checks against theory", [32, 25, 25, 24, 17, 20])
        table(checks, validation, [label, number, number, number, style(num_format="0.0000%"), money])
        checks.write("B10", "Mean MCSE measures sampling uncertainty in the average annual loss.", note)
        checks.write("B12", "Convergence using the first years of the same run (CAD)", style(bold=True))
        table(checks, convergence, [count, money, money, money], start=12)

        raw = sheet("Simulation Data", "Paired annual losses (CAD) and base claim counts", [15, 16, 20, 21, 26, 20, 20])
        raw.freeze_panes(5, 2)
        raw.autofilter(4, 1, len(data) + 4, len(data.columns))
        table(raw, data, [count, count] + [money]*5)
