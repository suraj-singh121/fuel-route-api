from django.test import TestCase

from routes.models import FuelStation
from routes.utils import find_state_for_point, haversine_miles


class UtilsTests(TestCase):
    def test_haversine_distance(self):
        # Distance between Chicago and Dallas is roughly 800 miles
        distance = haversine_miles(41.8781, -87.6298, 32.7767, -96.7970)
        self.assertTrue(750 < distance < 950)

    def test_find_state_for_point(self):
        # This point is inside Chicago, Illinois
        state = find_state_for_point(41.8781, -87.6298)
        self.assertEqual(state, "IL")


class FuelStationTests(TestCase):
    def test_cheapest_station_is_returned_first(self):
        FuelStation.objects.create(name="Expensive Stop", state="TX", price=4.50)
        FuelStation.objects.create(name="Cheap Stop", state="TX", price=2.75)

        cheapest = FuelStation.objects.filter(state="TX").order_by("price").first()
        self.assertEqual(cheapest.name, "Cheap Stop")
