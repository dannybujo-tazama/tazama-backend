from rest_framework import serializers
from .models import User, DriverProfile, Vehicle, CarpoolRoute, Booking, Message

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone_number', 'is_driver']

class DriverProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = DriverProfile
        fields = ['id', 'user', 'license_number', 'rating', 'profile_picture', 'wallet_balance']

class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'

class RoutePreviewSerializer(serializers.ModelSerializer):
    driver_name = serializers.CharField(source='driver.user.username', read_only=True)
    driver_photo = serializers.SerializerMethodField()
    class Meta:
        model = CarpoolRoute
        fields = ['id', 'driver_name', 'driver_photo', 'start_address', 'end_address', 'departure_time', 'price_per_seat', 'status']

    def get_driver_photo(self, obj):
        if obj.driver.profile_picture:
            return f"http://127.0.0.1:8000{obj.driver.profile_picture.url}"
        return None

class BookingSerializer(serializers.ModelSerializer):
    route = RoutePreviewSerializer(read_only=True)
    class Meta:
        model = Booking
        fields = ['id', 'route', 'status', 'created_at']

class CarpoolRouteSerializer(serializers.ModelSerializer):
    driver = serializers.PrimaryKeyRelatedField(read_only=True) 
    driver_name = serializers.CharField(source='driver.user.username', read_only=True)
    driver_photo = serializers.SerializerMethodField()
    bookings = serializers.SerializerMethodField()

    class Meta:
        model = CarpoolRoute
        fields = [
            'id', 'driver', 'driver_name', 'driver_photo', 
            'vehicle', 'start_address', 'end_address', 
            'departure_time', 'price_per_seat', 
            'available_seats', 'status', 'bookings'
        ]

    def get_bookings(self, obj):
        bookings = obj.bookings.all()
        return BookingSerializer(bookings, many=True).data

    def get_driver_photo(self, obj):
        if obj.driver.profile_picture:
            return f"http://127.0.0.1:8000{obj.driver.profile_picture.url}"
        return None

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    is_me = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ['id', 'booking', 'sender', 'sender_name', 'text', 'created_at', 'is_me']

    def get_is_me(self, obj):
        request = self.context.get('request')
        if request and request.user:
            return obj.sender == request.user
        return False