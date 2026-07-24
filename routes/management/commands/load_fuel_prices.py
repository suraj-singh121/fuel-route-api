import csv
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from routes.models import FuelStation


class Command(BaseCommand):
    help = "Loads fuel prices from the CSV file in the data/ folder into the database"

    def handle(self, *args, **kwargs):
        csv_path = os.path.join(settings.BASE_DIR, "data", "fuel_prices.csv")

        # Start fresh each time this command runs
        FuelStation.objects.all().delete()

        stations = []
        with open(csv_path, newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                try:
                    price = float(row["Retail Price"])
                except (ValueError, KeyError):
                    continue

                stations.append(FuelStation(
                    truckstop_id=row.get("OPIS Truckstop ID", ""),
                    name=row.get("Truckstop Name", "").strip(),
                    address=row.get("Address", "").strip(),
                    city=row.get("City", "").strip(),
                    state=row.get("State", "").strip(),
                    rack_id=row.get("Rack ID", ""),
                    price=price,
                ))

        FuelStation.objects.bulk_create(stations)
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(stations)} fuel stations"))
