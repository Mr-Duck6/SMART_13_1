import csv, json, math, os, random, time
from datetime import datetime
from pathlib import Path
import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
INTERVAL = max(1, int(os.getenv("PUBLISH_INTERVAL", "5")))
CSV_PATH = Path(os.getenv("CSV_PATH", "measurements.csv"))
CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smart-meter-simulator")
while True:
    try:
        client.connect(HOST, PORT, 60)
        break
    except Exception as exc:
        print(f"MQTT unavailable ({exc}); retrying in 3 sec", flush=True)
        time.sleep(3)
client.loop_start()

energy_kwh = 0.0
peak_kw = 0.0
samples = []
header = ["timestamp", "voltage_v", "current_a", "power_kw", "power_factor",
          "energy_kwh", "baseline_kw", "fridge_kw", "boiler_kw", "lighting_kw", "computer_kw"]
new_file = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
csv_file = CSV_PATH.open("a", newline="", encoding="utf-8")
writer = csv.DictWriter(csv_file, fieldnames=header)
if new_file:
    writer.writeheader()

def publish(name, value, unit=None):
    payload = {"value": round(float(value), 4)}
    if unit:
        payload["unit"] = unit
    client.publish(f"energy/meter/{name}", json.dumps(payload), qos=0, retain=True)

print("Smart Meter simulator started", flush=True)
try:
    while True:
        now = datetime.now().astimezone()
        hour = now.hour + now.minute / 60
        morning = 0.55 * math.exp(-((hour - 8.0) / 2.0) ** 2)
        evening = 0.95 * math.exp(-((hour - 20.0) / 2.5) ** 2)
        night_factor = 0.22 if hour < 6 or hour >= 23 else 0.0
        fridge = 0.12 + (0.10 if random.random() < 0.18 else 0.0)
        boiler = (1.6 if 6.5 < hour < 8.5 or 19 < hour < 21 else 0.0) * random.uniform(0.75, 1.0)
        lighting = (0.35 if hour < 7 or hour >= 18 else 0.08) * random.uniform(0.8, 1.2)
        computer = (0.28 if 9 < hour < 18 else 0.12) * random.uniform(0.8, 1.15)
        other = 0.18 + morning + evening + night_factor + random.uniform(0.0, 0.12)
        power_kw = fridge + boiler + lighting + computer + other
        pf = random.uniform(0.91, 0.99)
        voltage = random.uniform(228, 235)
        current = power_kw * 1000 / max(1, voltage * pf)
        energy_kwh += power_kw * (INTERVAL / 3600)
        peak_kw = max(peak_kw, power_kw)
        samples.append(power_kw)
        if len(samples) > 720:
            samples.pop(0)
        baseline = sum(samples) / len(samples)

        values = {
            "voltage": (voltage, "V"), "current": (current, "A"),
            "power": (power_kw, "kW"), "power_factor": (pf, ""),
            "energy": (energy_kwh, "kWh"), "peak": (peak_kw, "kW"),
            "baseline": (baseline, "kW"),
            "fridge": (fridge, "kW"), "boiler": (boiler, "kW"),
            "lighting": (lighting, "kW"), "computer": (computer, "kW"),
        }
        for key, (value, unit) in values.items():
            publish(key, value, unit)
        publish("tariff", 1.32 if hour >= 23 or hour < 7 else (6.60 if hour >= 18 else 2.64), "UAH/kWh")
        row = {"timestamp": now.isoformat(), "voltage_v": voltage, "current_a": current,
               "power_kw": power_kw, "power_factor": pf, "energy_kwh": energy_kwh,
               "baseline_kw": baseline, "fridge_kw": fridge, "boiler_kw": boiler,
               "lighting_kw": lighting, "computer_kw": computer}
        writer.writerow(row)
        csv_file.flush()
        print(f"{now:%H:%M:%S} | {power_kw:.2f} kW | {energy_kwh:.4f} kWh | peak {peak_kw:.2f} kW", flush=True)
        time.sleep(INTERVAL)
except KeyboardInterrupt:
    pass
finally:
    csv_file.close()
    client.loop_stop()
    client.disconnect()
