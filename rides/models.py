from django.contrib.auth.models import AbstractUser
from django.db import models
from django.contrib.gis.db import models as gis_models

# --- USERS ---
class User(AbstractUser):
    is_driver = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)

class DriverProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile')
    license_number = models.CharField(max_length=20)
    mpesa_number = models.CharField(max_length=15)
    rating = models.FloatField(default=5.0)
    profile_picture = models.ImageField(upload_to='driver_photos/', null=True, blank=True)
    wallet_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    commission_rate = models.DecimalField(max_digits=4, decimal_places=2, default=0.10) 

    def __str__(self):
        return f"{self.user.username} (Bal: {self.wallet_balance})"

class Vehicle(models.Model):
    driver = models.ForeignKey(DriverProfile, on_delete=models.CASCADE, related_name='vehicles')
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    plate_number = models.CharField(max_length=15, unique=True)
    capacity = models.IntegerField(default=4)

    def __str__(self):
        return f"{self.plate_number} - {self.model}"

# --- RIDES ---
class CarpoolRoute(models.Model):
    driver = models.ForeignKey(DriverProfile, on_delete=models.CASCADE, related_name='routes')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True)
    
    start_location = gis_models.PointField(srid=4326)
    end_location = gis_models.PointField(srid=4326)
    route_path = gis_models.LineStringField(srid=4326, blank=True, null=True)

    start_address = models.CharField(max_length=255)
    end_address = models.CharField(max_length=255)
    
    departure_time = models.DateTimeField()
    price_per_seat = models.DecimalField(max_digits=10, decimal_places=2)
    available_seats = models.IntegerField()
    
    STATUS_CHOICES = [('SCHEDULED', 'Scheduled'), ('ACTIVE', 'Active'), ('COMPLETED', 'Completed'), ('CANCELLED', 'Cancelled')]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.start_address} to {self.end_address}"

class Booking(models.Model):
    route = models.ForeignKey(CarpoolRoute, on_delete=models.CASCADE, related_name='bookings')
    passenger = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    seats_booked = models.IntegerField(default=1)
    status = models.CharField(max_length=20, default='CONFIRMED')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Booking: {self.passenger.username} on {self.route.id}"

# --- CHAT ---
class Message(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.username}: {self.text[:20]}"

# --- RATINGS ---
class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    driver = models.ForeignKey(DriverProfile, on_delete=models.CASCADE, related_name='reviews')
    passenger = models.ForeignKey(User, on_delete=models.CASCADE, related_name='left_reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)]) # 1 to 5
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rating} Stars for {self.driver.user.username}"

# --- NOTIFICATIONS ---
class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"To {self.user.username}: {self.title}"

# --- WALLET HISTORY (NEW) ---
class WalletTransaction(models.Model):
    driver = models.ForeignKey(DriverProfile, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2) # Positive (Deposit) or Negative (Deduction)
    description = models.CharField(max_length=255) # e.g. "Commission for Trip #12"
    transaction_type = models.CharField(max_length=20, choices=[('DEPOSIT', 'Deposit'), ('DEDUCTION', 'Deduction')])
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_type}: {self.amount} for {self.driver.user.username}"