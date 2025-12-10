from django.urls import path
from . import views
from core.mpesa.views import mpesa_callback_view
from django.contrib.auth import views as auth_views # You imported this but aren't using it

urlpatterns = [
    # ==================== 1. PUBLIC PAGES ====================
    path('', views.home, name='home'),
    path('contact/', views.contact_view, name='contact'),
    path('quote/', views.quote_calculator_view, name='quote_calculator'),

    # ==================== 2. AUTHENTICATION ====================
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ==================== 3. QUOTE MANAGEMENT (Step 2/3) ====================
    # The primary destination after logging in, if the user had a pending quote.
    path('quotes/', views.quotes_dashboard, name='quotes_dashboard'),
    path('quotes/<uuid:quote_id>/', views.quote_detail_view, name='quote_detail'),
    path('quotes/<uuid:quote_id>/delete/', views.delete_quote_view, name='delete_quote'),

    # Conversion flow: Converts a saved quote to a booking and typically redirects to payment/booking detail.
    path('quotes/<uuid:quote_id>/book/', views.convert_quote_to_booking_view, name='convert_quote_to_booking'),

    # ==================== 4. CUSTOMER DASHBOARD & BOOKINGS (Step 3/Conversion) ====================
    # This is the main customer dashboard showing confirmed/scheduled moves (Bookings)
    path('booking/<uuid:booking_id>/cancel/', views.cancel_booking_view, name='cancel_booking'),
    path('dashboard/', views.customer_dashboard, name='customer_dashboard'),
    
    # Legacy/Direct Booking flows (if still needed)
    path('detailed-booking/', views.detailed_booking, name='detailed_booking'),

    # Payment for an existing booking
    path('pay/<uuid:booking_id>/', views.initiate_payment, name='pay_with_mpesa'),
    path('mpesa/callback/', mpesa_callback_view, name='mpesa_callback'), # M-Pesa callback

    # ==================== 5. ADMIN PAGES ====================
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/booking/<uuid:booking_id>/update/', views.update_booking_status, name='update_booking_status'),
    path('admin/booking/<uuid:booking_id>/price/', views.update_booking_price, name='update_booking_price'),
    path('admin/booking/<uuid:booking_id>/delete/', views.admin_delete_booking_view, name='admin_delete_booking'),
]