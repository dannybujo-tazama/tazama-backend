from django.urls import path
from .views import (
    CreateRouteView, FindRouteView, custom_login, custom_signup, book_ride, 
    PassengerBookingsView, DriverRoutesView, DriverStatsView, PayCommissionView, 
    ChatView, UpdateTripStatusView, UpdateProfileView, SubmitReviewView, NotificationView,
    WalletHistoryView # <--- Import
)

urlpatterns = [
    path('create-route/', CreateRouteView.as_view(), name='create-route'),
    path('find-route/', FindRouteView.as_view(), name='find-route'),
    path('login/', custom_login, name='login'),
    path('signup/', custom_signup, name='signup'),
    path('book-ride/', book_ride, name='book-ride'),
    path('my-bookings/', PassengerBookingsView.as_view(), name='my-bookings'),
    path('my-driven-routes/', DriverRoutesView.as_view(), name='my-driven-routes'),
    path('driver-stats/', DriverStatsView.as_view(), name='driver-stats'),
    path('pay-commission/', PayCommissionView.as_view(), name='pay-commission'),
    path('chat/', ChatView.as_view(), name='chat'),
    path('update-trip-status/', UpdateTripStatusView.as_view(), name='update-trip-status'),
    path('update-profile/', UpdateProfileView.as_view(), name='update-profile'),
    path('submit-review/', SubmitReviewView.as_view(), name='submit-review'), 
    path('notifications/', NotificationView.as_view(), name='notifications'),
    path('wallet-history/', WalletHistoryView.as_view(), name='wallet-history'), # <--- New Path
]