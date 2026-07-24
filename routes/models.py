from django.db import models
class FuelStation(models.Model):
    truckstop_id = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=10)
    rack_id = models.CharField(max_length=20, blank=True)
    price = models.FloatField()
    def __str__(self):
        return f"{self.name} ({self.state}) - ${self.price}/gal"
