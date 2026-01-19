from django.contrib.auth.models import AbstractUser
from django.contrib.gis.db import models

from django.core.exceptions import ValidationError
import re
from django.utils import timezone
from datetime import timedelta
from django.contrib.gis.db import models as gis_models



class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('publisher', 'Publisher'),
        ('consumer', 'Consumer'),
        ('citizen', 'Citizen'),
    )
    
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='citizen')
    is_approved = models.BooleanField(default=False)  # For admin approval
    email_verified = models.BooleanField(default=False)  # For email verification
    verification_token = models.CharField(max_length=100, blank=True, null=True)  # For email verification
    verification_token_expiry = models.DateTimeField(blank=True, null=True)  # Token expiry
    last_password_change = models.DateTimeField(blank=True, null=True)  # For password history
    password_history = models.JSONField(default=list, blank=True)  # Store hashed passwords
    two_factor_enabled = models.BooleanField(default=False)  # For 2FA

    def set_password(self, raw_password):
        # Enforce password complexity: 8+ chars, uppercase, lowercase, number, special char
        if not re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$', raw_password):
            raise ValidationError(
                "Password must be at least 8 characters, include uppercase, lowercase, number, and special character."
            )
        # Store password in history (limit to last 5)
        if len(self.password_history) >= 5:
            self.password_history.pop(0)
        self.password_history.append(self._hash_password(raw_password))
        self.last_password_change = timezone.now()
        super().set_password(raw_password)

    def _hash_password(self, raw_password):
        from django.contrib.auth.hashers import make_password
        return make_password(raw_password)

    def save(self, *args, **kwargs):
        if self.user_type not in [choice[0] for choice in self.USER_TYPE_CHOICES]:
            raise ValueError("Invalid user type")
        super().save(*args, **kwargs)
   


class GISData(gis_models.Model):
    name = gis_models.CharField(max_length=100)
    geom = gis_models.GeometryField(null=True, blank=True)  # For vector data
    raster_file = gis_models.FileField(upload_to='rasters/', null=True, blank=True)  # For GeoTIFF, Img
    vector_file = gis_models.FileField(upload_to='vectors/', null=True, blank=True)  # For SHP, GeoJSON, etc.
    metadata = gis_models.JSONField(default=dict)  # OGC CSW metadata
    is_public = gis_models.BooleanField(default=False)
    created_by = gis_models.ForeignKey(User, on_delete=gis_models.CASCADE)
    created_at = gis_models.DateTimeField(auto_now_add=True)
    approved = gis_models.BooleanField(default=False)  # Admin approval for publishing


class UploadedLayer(models.Model):
    name = models.CharField(max_length=255)
    file_format = models.CharField(max_length=50, default='unknown')
    uploaded_file = models.FileField(upload_to='uploads/')
    geom = gis_models.GeometryField(srid=4326, null=True, blank=True)
    
    def __str__(self):
        return self.name
    
class VectorLayer(models.Model):
    name = models.CharField(max_length=255)
    file_format = models.CharField(max_length=50)
    uploaded_file = models.FileField(upload_to='vector/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class SubLayer(models.Model):
    vector_layer = models.ForeignKey(VectorLayer, on_delete=models.CASCADE, related_name="sublayers")
    name = models.CharField(max_length=255)  # e.g. Buildings, Roads, Rivers
    geometry_type = models.CharField(max_length=50, null=True, blank=True)  # Point, Line, Polygon
    srid = models.IntegerField(default=4326)

    def __str__(self):
        return f"{self.vector_layer.name} - {self.name}"

class RasterLayer(models.Model):
    name = models.CharField(max_length=255)
    raster_file = models.FileField(upload_to='raster/')
    bounds_north = models.FloatField()
    bounds_south = models.FloatField()
    bounds_east = models.FloatField()
    bounds_west = models.FloatField()
    uploaded_at = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return self.name 