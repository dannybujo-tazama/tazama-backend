from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, DriverProfile, Vehicle, CarpoolRoute

# 1. Custom User Admin (To show 'is_driver' and 'phone_number')
class CustomUserAdmin(UserAdmin):
    model = User
    # Add our custom fields to the "Personal Info" section
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('is_driver', 'phone_number')}),
    )
    # Add them to the "Add User" screen too
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('is_driver', 'phone_number')}),
    )
    list_display = ['username', 'email', 'phone_number', 'is_driver', 'is_staff']

# Register the models
admin.site.register(User, CustomUserAdmin)
admin.site.register(DriverProfile)
admin.site.register(Vehicle)
admin.site.register(CarpoolRoute)