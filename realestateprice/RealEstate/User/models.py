from django.db import models


class RealEstate(models.Model):
    location = models.CharField(max_length=400)
    size = models.CharField(max_length=400)
    sqft = models.CharField(max_length=400)
    bhk = models.CharField(max_length=400)
    bath = models.CharField(max_length=400)
    price = models.CharField(max_length=400)

    def __str__(self):
        return "%s - %s" % (self.location, self.size)
