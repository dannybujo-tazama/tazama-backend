from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth import authenticate, get_user_model
from django.contrib.gis.geos import Point, LineString
from decimal import Decimal
from .models import CarpoolRoute, Vehicle, DriverProfile, Booking, Message, Review, Notification, WalletTransaction # <--- Added WalletTransaction
from .serializers import CarpoolRouteSerializer, BookingSerializer, MessageSerializer

# --- AUTH ---
@api_view(['POST'])
@permission_classes([AllowAny])
def custom_login(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(username=username, password=password)
    if user:
        return Response({
            "status": "success",
            "user_id": user.id,
            "username": user.username,
            "is_driver": user.is_driver,
            "phone": user.phone_number
        })
    return Response({"status": "error", "message": "Invalid credentials"}, status=401)

@api_view(['POST'])
@permission_classes([AllowAny])
def custom_signup(request):
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email')
    phone = request.data.get('phone')
    is_driver = request.data.get('is_driver', False)

    try:
        if get_user_model().objects.filter(username=username).exists():
            return Response({"status": "error", "message": "Username taken"}, status=400)
        
        user = get_user_model().objects.create_user(username=username, password=password, email=email, is_driver=is_driver, phone_number=phone)

        if is_driver:
            DriverProfile.objects.create(user=user, license_number="PENDING", mpesa_number=phone or "0000")
            Vehicle.objects.create(driver=user.driver_profile, make="Generic", model="Car", plate_number=f"TEMP-{user.id}")

        return Response({"status": "success", "user_id": user.id, "username": user.username, "is_driver": user.is_driver}, status=201)

    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=400)

# --- DRIVER ACTIONS ---
class CreateRouteView(generics.CreateAPIView):
    queryset = CarpoolRoute.objects.all()
    serializer_class = CarpoolRouteSerializer

    def perform_create(self, serializer):
        driver_id = self.request.data.get('driver_id')
        if not driver_id:
             driver_profile = DriverProfile.objects.first()
        else:
             driver_profile = DriverProfile.objects.get(user_id=driver_id)
             
        if driver_profile.wallet_balance < -1000:
             raise Exception("Wallet limit reached.")

        vehicle = driver_profile.vehicles.first()
        data = self.request.data
        start = Point(float(data['start_lng']), float(data['start_lat']))
        end = Point(float(data['end_lng']), float(data['end_lat']))
        
        serializer.save(driver=driver_profile, vehicle=vehicle, start_location=start, end_location=end, route_path=LineString(start, end), status='SCHEDULED')

class DriverRoutesView(generics.ListAPIView):
    serializer_class = CarpoolRouteSerializer
    def get_queryset(self):
        driver_id = self.request.query_params.get('driver_id')
        if driver_id:
            return CarpoolRoute.objects.filter(driver__user_id=driver_id).order_by('-departure_time')
        return CarpoolRoute.objects.none()

class DriverStatsView(views.APIView):
    def get(self, request):
        driver_id = request.query_params.get('driver_id')
        try:
            profile = DriverProfile.objects.get(user_id=driver_id)
            return Response({"wallet_balance": profile.wallet_balance, "rating": profile.rating})
        except DriverProfile.DoesNotExist:
            return Response({"error": "Not found"}, status=404)

# --- PASSENGER ACTIONS ---
class FindRouteView(views.APIView):
    def post(self, request):
        try:
            data = request.data
            pickup = Point(float(data['pickup_lng']), float(data['pickup_lat']), srid=4326)
            dropoff = Point(float(data['dropoff_lng']), float(data['dropoff_lat']), srid=4326)
            
            routes = CarpoolRoute.objects.filter(status='SCHEDULED', available_seats__gte=1, route_path__dwithin=(pickup, 5000)).filter(route_path__dwithin=(dropoff, 5000)).order_by('departure_time')
            serializer = CarpoolRouteSerializer(routes, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response({"error": str(e)}, status=400)

@api_view(['POST'])
@permission_classes([AllowAny])
def book_ride(request):
    route_id = request.data.get('route_id')
    user_id = request.data.get('user_id')
    
    try:
        route = CarpoolRoute.objects.get(id=route_id)
        user = get_user_model().objects.get(id=user_id)
        driver = route.driver

        if driver.wallet_balance < -1000:
             return Response({"status": "error", "message": "Driver unavailable."}, status=400)

        if route.available_seats > 0:
            Booking.objects.create(route=route, passenger=user)
            route.available_seats -= 1
            route.save()
            
            # --- DEDUCT COMMISSION & LOG ---
            price = Decimal(route.price_per_seat)
            commission = price * driver.commission_rate
            driver.wallet_balance -= commission
            driver.save()
            
            WalletTransaction.objects.create(
                driver=driver,
                amount=-commission,
                description=f"Commission: {user.username} (Trip #{route.id})",
                transaction_type='DEDUCTION'
            )
            
            # --- NOTIFY DRIVER ---
            Notification.objects.create(
                user=driver.user,
                title="New Booking!",
                message=f"{user.username} booked a seat on your ride to {route.end_address}."
            )

            return Response({"status": "success", "message": "Booked!"})
        else:
            return Response({"status": "error", "message": "Full!"}, status=400)

    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=400)

class PassengerBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    def get_queryset(self):
        user_id = self.request.query_params.get('user_id')
        if user_id:
            return Booking.objects.filter(passenger_id=user_id).order_by('-created_at')
        return Booking.objects.none()

# --- FINANCE ---
class PayCommissionView(views.APIView):
    def post(self, request):
        driver_id = request.data.get('driver_id')
        amount = request.data.get('amount')
        try:
            driver = DriverProfile.objects.get(user_id=driver_id)
            payment = Decimal(amount)
            driver.wallet_balance += payment
            driver.save()
            
            # --- LOG DEPOSIT ---
            WalletTransaction.objects.create(
                driver=driver,
                amount=payment,
                description="M-Pesa Top Up",
                transaction_type='DEPOSIT'
            )

            return Response({"status": "success", "new_balance": driver.wallet_balance, "message": f"Payment received!"})
        except Exception as e:
            return Response({"status": "error", "message": str(e)}, status=400)

# --- CHAT ---
class ChatView(views.APIView):
    def get(self, request):
        booking_id = request.query_params.get('booking_id')
        messages = Message.objects.filter(booking_id=booking_id).order_by('created_at')
        serializer = MessageSerializer(messages, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        booking_id = request.data.get('booking_id')
        sender_id = request.data.get('sender_id')
        text = request.data.get('text')
        
        try:
            booking = Booking.objects.get(id=booking_id)
            sender = get_user_model().objects.get(id=sender_id)
            Message.objects.create(booking=booking, sender=sender, text=text)
            return Response({"status": "success", "message": "Sent!"}, status=201)
        except Exception as e:
            return Response({"error": str(e)}, status=400)

# --- LIFECYCLE ---
class UpdateTripStatusView(views.APIView):
    def post(self, request):
        route_id = request.data.get('route_id')
        new_status = request.data.get('status') 
        try:
            route = CarpoolRoute.objects.get(id=route_id)
            route.status = new_status
            route.save()

            # --- NOTIFY PASSENGERS ---
            bookings = Booking.objects.filter(route=route)
            for booking in bookings:
                Notification.objects.create(
                    user=booking.passenger,
                    title=f"Trip Update: {new_status}",
                    message=f"Your ride to {route.end_address} is now {new_status}."
                )

            return Response({"status": "success", "message": f"Trip marked as {new_status}"})
        except Exception as e:
            return Response({"error": str(e)}, status=400)

# --- PROFILE ---
class UpdateProfileView(views.APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        user_id = request.data.get('user_id')
        try:
            if 'profile_picture' in request.FILES:
                driver = DriverProfile.objects.get(user_id=user_id)
                driver.profile_picture = request.FILES['profile_picture']
                driver.save()
            plate = request.data.get('plate_number')
            model = request.data.get('car_model')
            if plate or model:
                driver = DriverProfile.objects.get(user_id=user_id)
                vehicle = driver.vehicles.first()
                if not vehicle:
                    vehicle = Vehicle.objects.create(driver=driver, make="Generic", model="Car", plate_number=f"TEMP-{user_id}")
                if plate: vehicle.plate_number = plate
                if model: vehicle.model = model
                vehicle.save()
            return Response({"status": "success", "message": "Profile Updated!"})
        except Exception as e:
            return Response({"error": str(e)}, status=400)

# --- RATINGS ---
class SubmitReviewView(views.APIView):
    def post(self, request):
        booking_id = request.data.get('booking_id')
        rating = request.data.get('rating')
        comment = request.data.get('comment')

        try:
            booking = Booking.objects.get(id=booking_id)
            if hasattr(booking, 'review'):
                 return Response({"status": "error", "message": "Already reviewed"}, status=400)
            
            driver = booking.route.driver
            
            Review.objects.create(
                booking=booking,
                driver=driver,
                passenger=booking.passenger, 
                rating=rating,
                comment=comment
            )

            reviews = driver.reviews.all()
            if reviews:
                avg = sum([r.rating for r in reviews]) / len(reviews)
                driver.rating = round(avg, 1)
                driver.save()

            return Response({"status": "success", "new_rating": driver.rating})

        except Exception as e:
            return Response({"error": str(e)}, status=400)

# --- NOTIFICATIONS ---
class NotificationView(views.APIView):
    def get(self, request):
        user_id = request.query_params.get('user_id')
        notifications = Notification.objects.filter(user_id=user_id).order_by('-created_at')
        data = [{
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at
        } for n in notifications]
        return Response(data)

    def post(self, request):
        # Mark all as read
        user_id = request.data.get('user_id')
        Notification.objects.filter(user_id=user_id, is_read=False).update(is_read=True)
        return Response({"status": "success"})

# --- 13. WALLET HISTORY (NEW) ---
class WalletHistoryView(views.APIView):
    def get(self, request):
        driver_id = request.query_params.get('driver_id')
        transactions = WalletTransaction.objects.filter(driver__user_id=driver_id).order_by('-timestamp')
        
        data = [{
            "id": t.id,
            "amount": t.amount,
            "description": t.description,
            "type": t.transaction_type,
            "date": t.timestamp.strftime("%Y-%m-%d %H:%M")
        } for t in transactions]
        
        return Response(data)