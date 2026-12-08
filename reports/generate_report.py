import argparse, csv, calendar
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "measurements.csv"
OUT = ROOT / "reports" / "generated"
TARIFFS = {"night": 1.32, "day": 2.64, "peak": 6.60}
DEMAND_RATE = 120.0

def period(dt):
    h = dt.hour
    return "night" if h >= 23 or h < 7 else ("peak" if h >= 18 else "day")

def main():
    parser = argparse.ArgumentParser(description="Generate monthly energy report")
    parser.add_argument("--month", required=True, help="YYYY-MM")
    parser.add_argument("--input", default=str(DATA))
    args = parser.parse_args()
    year, month = map(int, args.month.split("-"))
    rows = []
    with open(args.input, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            dt = datetime.fromisoformat(row["timestamp"])
            if dt.year == year and dt.month == month:
                rows.append((dt, row))
    OUT.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise SystemExit(f"No measurements found for {args.month}. Keep simulator running and try again.")
    energy_by_period = defaultdict(float)
    peak = 0.0
    power_sum = 0.0
    for i, (dt, row) in enumerate(rows):
        power = float(row["power_kw"])
        peak = max(peak, power)
        power_sum += power
        if i:
            prev_dt, prev = rows[i-1]
            hours = max(0, (dt-prev_dt).total_seconds()/3600)
            # Integrate interval using the previous sample power.
            energy_by_period[period(prev_dt)] += float(prev["power_kw"]) * hours
    energy_cost = sum(energy_by_period[p] * TARIFFS[p] for p in TARIFFS)
    demand_charge = peak * DEMAND_RATE
    total = energy_cost + demand_charge
    stem = f"energy-report-{args.month}"
    csv_path = OUT / f"{stem}.csv"
    html_path = OUT / f"{stem}.html"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Metric", "Value", "Unit"])
        w.writerow(["Period", args.month, ""])
        for p in ("night", "day", "peak"):
            w.writerow([f"{p.title()} energy", round(energy_by_period[p], 4), "kWh"])
            w.writerow([f"{p.title()} energy cost", round(energy_by_period[p]*TARIFFS[p], 2), "UAH"])
        w.writerow(["Peak demand", round(peak, 3), "kW"])
        w.writerow(["Demand charge", round(demand_charge, 2), "UAH"])
        w.writerow(["Estimated total", round(total, 2), "UAH"])
        w.writerow(["Samples", len(rows), ""])
    body = "".join(f"<tr><td>{escape(p.title())}</td><td>{energy_by_period[p]:.3f}</td><td>{energy_by_period[p]*TARIFFS[p]:.2f}</td></tr>" for p in ("night","day","peak"))
    html_path.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Energy report {args.month}</title>
<style>body{{font:16px system-ui;max-width:850px;margin:40px auto;padding:0 18px}}table{{border-collapse:collapse;width:100%}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}.total{{font-size:1.4em;font-weight:bold}}</style>
<h1>Energy Monitoring — {args.month}</h1><p>Demonstration tariff report based on {len(rows)} recorded samples.</p>
<table><tr><th>Period</th><th>Energy (kWh)</th><th>Energy cost (UAH)</th></tr>{body}</table>
<h2>Demand</h2><p>Peak demand: {peak:.3f} kW</p><p>Demand charge: {demand_charge:.2f} UAH</p>
<p class="total">Estimated total: {total:.2f} UAH</p>
<p>Tariffs: night 1.32, day 2.64, peak 6.60 UAH/kWh. Demand charge: 120 UAH/kW.</p></html>""", encoding="utf-8")
    print(f"Created: {csv_path}\nCreated: {html_path}")
    print(f"Estimated total: {total:.2f} UAH")

if __name__ == "__main__":
    main()
