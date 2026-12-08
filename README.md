# Energy Monitoring System
Програмна система моніторингу електроспоживання з емулятором Smart Meter, MQTT, openHAB 4, persistence rrd4j та генерацією місячних звітів.

## Можливості
- Емуляція напруги (V), струму (A), активної потужності (kW), коефіцієнта потужності (PF).
- Накопичення енергії (kWh).
- Імітація навантажень холодильника, бойлера, освітлення та комп'ютера.
- Профіль споживання залежно від часу доби.
- Розрахунок базового навантаження, пікового попиту та вартості.
- Імітація тарифів день/ніч/пік.
- Історія значень у rrd4j та графіки openHAB.
- CSV-лог вимірювань та генератор місячного HTML/CSV-звіту.

## Архітектура
Python Smart Meter → MQTT/Mosquitto → openHAB MQTT Binding → Items/Rules → rrd4j/Sitemap
Симулятор публікує кожне значення окремим MQTT topic з JSON-повідомленням `{"value": ...}`. Також він записує вимірювання у `data/measurements.csv`.

## Тарифна структура
| Період | Час | Тариф |
|---|---|---:|
| Ніч | 23:000-7:00 | 1.32 UAH/kWh |
| День | 07:00-18:00 | 2.64 UAH/kWh |
| Пік | 18:00-23:00 | 6.60 UAH/kWh |
Додатковий умовний demand charge: 120 UAH за кожен kW місячного пікового попиту.

## Структура
```text
energy-monitoring-system/
├── docker-compose.yml
├── mosquitto/config/mosquitto.conf
├── simulator/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── simulator.py
├── openhab/conf/
│   ├── services/addons.cfg
│   ├── things/energy.things
│   ├── items/energy.items
│   ├── rules/energy.rules
│   ├── persistence/rrd4j.persist
│   └── sitemaps/energy.sitemap
├── reports/generate_report.py
└── data/
```

## Запуск
1) docker compose config
2) docker compose up -d --build
3) docker compose ps
4) http://localhost:8080 або http://localhost:8080/basicui/app?sitemap=energy

Логи:
docker compose logs -f simulator
docker compose logs -f openhab
docker compose logs -f mosquitto

Зупинка:
docker compose down

## Перевірка MQTT
docker compose exec mosquitto mosquitto_sub -h localhost -t "energy/#" -v


## Генерація звіту
Після накопичення CSV-даних:
python reports/generate_report.py --month 2026-12

## Логіка аналітики
- Energy total: накопичувальний лічильник симулятора.
- Energy cost: openHAB rule обчислює приріст kWh та множить його на поточний тариф.
- Peak demand: максимальна зафіксована потужність.
- Baseline: середній рівень потужності, який надсилає симулятор як оцінку типового навантаження.
- Appliance disaggregation: симулятор окремо публікує потужність умовних приладів; сума приладів формує загальне навантаження.

## Приклад для звіту
Якщо за день спожито 8.5 kWh: 3 kWh уночі, 4 kWh вдень і 1.5 kWh у піковий період, енергетична складова вартості: 3 * 1.32 + 4 * 2.64 + 1.5 * 6.60 = 28.38 UAH
Якщо максимальний попит за місяць дорівнював 3.2 kW, умовна demand charge становитиме 3.2 * 120 = 384 UAH.

## AI
Під час виконання завдання ШІ не був використовуваний.
