"""Generate two deterministic, fictional retail batches; no real records."""
import csv
import random
from pathlib import Path
from warehouse import REQUIRED

rng = random.Random(42)
categories = ("Stationery", "Garden", "Home", "Kitchen")
out = Path("demo")
out.mkdir(exist_ok=True)
for month in (1, 2):
    with (out / f"orders_2026_{month:02d}.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(REQUIRED)
        for i in range(120):
            product = rng.randrange(1, 17)
            category = categories[(product - 1) // 4]
            cost = rng.randrange(300, 2401)
            price = cost + rng.randrange(50, 1801)
            writer.writerow((f"X{month}-{i+1:04d}", f"2026-{month:02d}-{rng.randrange(1,29):02d}",
                             f"SKU-{product:02d}", category, rng.randrange(1, 9), price, cost))
