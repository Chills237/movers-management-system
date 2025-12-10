from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Sum
from decimal import Decimal
import json
from django.contrib.auth.decorators import user_passes_test

from .models import Booking, Payment, Quote
from .forms import SimpleContactForm, BookingForm, ContactForm, QuoteCalculatorForm


# ==================== HOME ====================
def home(request):
    """Display homepage"""
    return render(request, 'home.html')


# ==================== AUTHENTICATION ====================
def register_view(request):
    """User registration with pending quote handling"""
    if request.user.is_authenticated:
        return redirect('quotes_dashboard')
    
    if request.method == 'POST':
        try:
            username = request.POST.get('username')
            email = request.POST.get('email')
            password1 = request.POST.get('password1')
            password2 = request.POST.get('password2')
            first_name = request.POST.get('first_name', '')
            last_name = request.POST.get('last_name', '')
            phone = request.POST.get('phone', '')
            
            # Validate
            if password1 != password2:
                messages.error(request, "Passwords don't match")
                return redirect('register')
            
            if User.objects.filter(username=username).exists():
                messages.error(request, "Username already exists")
                return redirect('register')
            
            if User.objects.filter(email=email).exists():
                messages.error(request, "Email already registered")
                return redirect('register')
            
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name
            )
            
            # Login automatically
            login(request, user)
            
            # Check for pending quote in session
            pending_quote_id = request.session.get('pending_quote_id')
            if pending_quote_id:
                try:
                    quote = Quote.objects.get(quote_id=pending_quote_id)
                    quote.user = user
                    quote.save()
                    del request.session['pending_quote_id']
                    messages.success(request, f'Welcome {first_name}! Your quote (KES {quote.estimated_amount:,.2f}) has been saved.')
                except Quote.DoesNotExist:
                    messages.success(request, f"Welcome {first_name}! Your account has been created.")
            else:
                messages.success(request, f"Welcome {first_name}! Your account has been created.")
            
            return redirect('quotes_dashboard')
            
        except Exception as e:
            messages.error(request, f"Registration failed: {str(e)}")
            return redirect('register')
    
    return render(request, 'registration/register.html')


def login_view(request):
    """User login with pending quote retrieval"""
    if request.user.is_authenticated:
        return redirect('quotes_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Check for pending quote in session
            pending_quote_id = request.session.get('pending_quote_id')
            if pending_quote_id:
                try:
                    quote = Quote.objects.get(quote_id=pending_quote_id)
                    quote.user = user
                    quote.save()
                    del request.session['pending_quote_id']
                    messages.success(request, f' Welcome back! Your quote (KES {quote.estimated_amount:,.2f}) has been saved.')
                except Quote.DoesNotExist:
                    messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            else:
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            
            # Redirect based on user type
            if user.is_staff:
                return redirect('admin_dashboard')
            else:
                return redirect('quotes_dashboard')  # Changed from customer_dashboard
        else:
            messages.error(request, "Invalid username or password")
            return redirect('login')
    
    return render(request, 'registration/login.html')


def logout_view(request):
    """User logout"""
    logout(request)
    messages.info(request, ' You have been logged out successfully.')
    return redirect('home')

# --- Helper Function for Admin Access ---
def is_admin(user):
    """Checks if the user is active and has staff (admin) privileges."""
    return user.is_active and user.is_staff

    
# ==================== STEP 1: CONTACT US ====================
def contact_view(request):
    """Contact form - works without login, sends email to admin"""
    if request.method == 'POST':
        # Get data directly from POST request
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        message = request.POST.get('message')
        
        # --- Handle missing 'subject' ---
        # Since the form doesn't have a subject field, create one for the admin email
        email_subject = f"New Contact from Homepage: {name}" 
        
        # Simple validation (Add more if needed, e.g., using Python's 're')
        if not all([name, email, message]):
             messages.error(request, 'Please fill in all required fields.')
             return render(request, 'contact.html') # or redirect('contact') if contact page is separate
        
        email_body = f"""
New contact form submission:

Name: {name}
Email: {email}
Phone: {phone}

Message:
{message}
        """
        
        try:
            # Send email to admin
            send_mail(
                subject=email_subject, # Use the generated subject
                message=email_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.ADMIN_EMAIL],
                fail_silently=False,
            )
            messages.success(request, ' Your message has been sent successfully! We will get back to you soon.')
            return redirect('home') # Redirect back to home after successful form on home.html
        except Exception as e:
            messages.error(request, f'Failed to send message. Please try again or call us directly.')
            print(f"Email error: {e}")

    # If GET request, show the original contact page (which should use ContactForm if it's rendered separately)
    try:
        # Assuming you still want to render the contact page with a Django Form 
        # when a user navigates directly to the /contact/ URL.
        form = ContactForm()
    except NameError:
        # Handle case where ContactForm might not be defined or imported
        form = None 
    
    return render(request, 'contact.html', {'form': form})

# ==================== STEP 2: GET QUOTE ====================
def calculate_quote_amount(house_size, distance, floor_level):
    """Calculate quote amount based on parameters"""
    # Base rates by house size
    base_rates = {
        'studio': 3000,
        '1-bedroom': 5000,
        '2-bedroom': 8000,
        '3-bedroom': 12000,
        '4-bedroom': 18000,
        'office': 15000,
    }
    
    base_amount = base_rates.get(house_size, 5000)
    
    # Distance charges: KES 50 per km after first 10km
    distance_charge = max(0, (distance - 10)) * 50
    
    # Floor level charges: KES 500 per floor above ground
    floor_charge = max(0, floor_level) * 500
    
    total = base_amount + distance_charge + floor_charge
    return Decimal(str(total))


def quote_calculator_view(request):
    """Quote calculator - saves to DB, handles authentication-based redirects or rendering"""
    
    form = QuoteCalculatorForm(request.POST or None, user=request.user)
    calculated_quote = None 

    if request.method == 'POST':
        if form.is_valid():
            quote = form.save(commit=False)
            
            # Calculate amount (using your helper function)
            quote.estimated_amount = calculate_quote_amount(
                quote.house_size,
                quote.distance,
                quote.floor_level
            )
            
            # Link to user if authenticated
            if request.user.is_authenticated:
                quote.user = request.user
                if not quote.name:
                    quote.name = request.user.get_full_name() or request.user.username
                if not quote.email:
                    quote.email = request.user.email
            
            quote.save()
            
            request.session['pending_quote_id'] = str(quote.quote_id)
            
            # --- THE CRITICAL FIX ---
            if not request.user.is_authenticated:
                # ANONYMOUS: Redirect to login
                messages.info(request, ' Please login to save this quote and view it in your dashboard.')
                return redirect('login')
            else:
                # AUTHENTICATED: RENDER the result on the same page
                messages.success(request, f' Quote calculated and saved! Estimated cost: KES {quote.estimated_amount:,.2f}')
                calculated_quote = quote 
            # --- END FIX ---

    # Fall-through for GET requests and successful AUTHENTICATED POST requests
    else:
        # Load form for GET request
        pass # The form instantiation is already at the top

    # FINAL RENDER: This ensures the template is rendered with the 'calculated_quote' object
    context = {
        'form': form,
        'calculated_quote': calculated_quote 
    }
    
    return render(request, 'quote_calculator.html', context)

# ==================== STEP 3: QUOTES DASHBOARD ====================
@login_required
def quotes_dashboard(request):
    """Display all user's quotes with stats and booking options"""
    # Get all quotes for this user
    quotes = Quote.objects.filter(user=request.user).order_by('-created_at')
    
    # Calculate stats
    total_quotes = quotes.count()
    pending_quotes = quotes.filter(is_converted=False).count()
    converted_quotes = quotes.filter(is_converted=True).count()
    total_estimated = quotes.aggregate(total=Sum('estimated_amount'))['total'] or 0
    
    stats = {
        'total_quotes': total_quotes,
        'pending_quotes': pending_quotes,
        'converted_quotes': converted_quotes,
        'total_estimated': total_estimated,
    }
    
    context = {
        'quotes': quotes,
        'stats': stats,
    }
    
    return render(request, 'quotes_dashboard.html', context)

@login_required
def cancel_booking_view(request, booking_id):
    """
    Allows a logged-in user to cancel and delete their own pending booking.
    Confirmed/Paid bookings are protected and can only be managed by Admin.
    """
    # 1. Get the booking, ensuring it belongs to the current user
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)

    # 2. Define the statuses that the user is allowed to delete/cancel
    ALLOWED_STATUSES_FOR_USER_DELETE = ['pending', 'unconfirmed'] 
    
    if str(booking.status) in ALLOWED_STATUSES_FOR_USER_DELETE:
        # Check if the request is a POST (secure method for deletion)
        if request.method == 'POST':
            # 3. Delete the booking from the database
            booking.delete()
            messages.success(request, f"Booking ID {booking.get_short_id()} has been successfully cancelled and deleted.")
            return redirect('customer_dashboard')
        
        # If user navigates via GET, redirect them back (should not happen with the button below)
        return redirect('customer_dashboard')
        
    else:
        # 4. Deny deletion if the status is confirmed/paid
        messages.error(request, f"Booking ID {booking.get_short_id()} cannot be deleted as its status is '{booking.get_status_display()}'. Please contact admin for changes.")
        return redirect('customer_dashboard')

@login_required
def quote_detail_view(request, quote_id):
    """View individual quote details"""
    quote = get_object_or_404(Quote, quote_id=quote_id, user=request.user)
    return render(request, 'quote_detail.html', {'quote': quote})


@login_required
def convert_quote_to_booking_view(request, quote_id):
    """Convert a quote to a booking"""
    quote = get_object_or_404(Quote, quote_id=quote_id, user=request.user)
    
    # Check if already converted
    if quote.is_converted:
        messages.warning(request, 'This quote has already been converted to a booking.')
        return redirect('customer_dashboard')
    
    if request.method == 'POST':
        # Get form data
        move_date = request.POST.get('move_date')
        from_location = request.POST.get('from_location')
        to_location = request.POST.get('to_location')
        message = request.POST.get('message', '')
        
        try:
            # Create booking from quote
            booking = Booking.objects.create(
                user=request.user,
                name=quote.name or request.user.get_full_name(),
                email=quote.email or request.user.email,
                phone=quote.phone,
                house_size=quote.house_size,
                distance=quote.distance,
                floor_level=quote.floor_level,
                estimated_amount=quote.estimated_amount,
                move_date=move_date,
                from_location=from_location,
                to_location=to_location,
                message=message,
                status='pending'
            )
            
            # Mark quote as converted
            quote.is_converted = True
            quote.converted_booking = booking
            quote.save()
            
            messages.success(request, f'Quote converted to booking! Booking ID: {booking.get_short_id()}')
            return redirect('customer_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error creating booking: {str(e)}')
            return redirect('convert_quote_to_booking', quote_id=quote_id)
    
    context = {
        'quote': quote,
    }
    
    return render(request, 'convert_quote.html', context)


@login_required
def delete_quote_view(request, quote_id):
    """Delete a quote"""
    quote = get_object_or_404(Quote, quote_id=quote_id, user=request.user)
    
    if quote.is_converted:
        messages.error(request, 'Cannot delete a quote that has been converted to a booking.')
        return redirect('quotes_dashboard')
    
    quote.delete()
    messages.success(request, 'Quote deleted successfully.')
    return redirect('quotes_dashboard')

def detailed_booking(request):
    """OPTIONAL: Detailed booking form with all fields"""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        
        if form.is_valid():
            try:
                booking = form.save(commit=False)
                booking.user = request.user if request.user.is_authenticated else None
                booking.status = 'pending'
                
                # Calculate price based on house size
                house_prices = {
                    'studio': 3000,
                    '1-bedroom': 5000,
                    '2-bedroom': 8000,
                    '3-bedroom': 12000,
                    '4-bedroom': 15000,
                    'office': 20000,
                }
                booking.estimated_amount = house_prices.get(booking.house_size, 5000)
                booking.save()
                
                messages.success(
                    request,
                    f"Booking created! Estimated: KES {booking.estimated_amount:,.2f}. "
                    f"ID: {booking.get_short_id()}"
                )
                
                return redirect('customer_dashboard')
                
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
                return redirect('detailed_booking')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = BookingForm()
    
    return render(request, 'detailed_booking.html', {'form': form})


# ==================== CUSTOMER DASHBOARD (BOOKINGS) ====================
@login_required
def customer_dashboard(request):
    """Customer dashboard - view only current user's bookings"""
    # Filter bookings by current logged-in user
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
    
    # Calculate stats
    total_bookings = bookings.count()
    pending_bookings = bookings.filter(status='pending').count()
    completed_bookings = bookings.filter(status='completed').count()
    total_spent = bookings.filter(
        status__in=['paid', 'confirmed', 'completed']
    ).aggregate(total=Sum('estimated_amount'))['total'] or 0
    
    stats = {
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'completed_bookings': completed_bookings,
        'total_spent': total_spent,
    }
    
    context = {
        'bookings': bookings,
        'stats': stats,
    }
    
    return render(request, 'customer_dashboard.html', context)


# ==================== ADMIN DASHBOARD ====================

@user_passes_test(is_admin)
def admin_dashboard(request):
    """Admin dashboard - view all bookings"""
    bookings = Booking.objects.all().order_by('-created_at')
    
    # Calculate stats (Optional improvement: calculate the missing stats used in the template)
    total_bookings = bookings.count()
    pending_count = bookings.filter(status='pending').count()
    paid_count = bookings.filter(status='paid').count()
    completed_count = bookings.filter(status='completed').count()
    
    # Filter by status if requested
    status_filter = request.GET.get('status')
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    context = {
        'bookings': bookings,
        'status_choices': Booking.STATUS_CHOICES,
        'current_filter': status_filter,
        # Pass the calculated stats for the dashboard cards
        'total_bookings': total_bookings,
        'pending_count': pending_count,
        'paid_count': paid_count,
        'completed_count': completed_count,
    }
    
    return render(request, 'admin_dashboard.html', context)


@user_passes_test(is_admin)
def update_booking_status(request, booking_id):
    """Admin: Update booking status"""
    if request.method == 'POST':
        booking = get_object_or_404(Booking, booking_id=booking_id)
        new_status = request.POST.get('status')
        
        if new_status in dict(Booking.STATUS_CHOICES):
            booking.status = new_status
            booking.save()
            # Optional: Add email notification here
            messages.success(request, f"Booking {booking.get_short_id()} updated to {new_status}")
        else:
            messages.error(request, "Invalid status")
    
    return redirect('admin_dashboard')


@user_passes_test(is_admin)
def update_booking_price(request, booking_id):
    """Admin: Update booking estimated amount"""
    if request.method == 'POST':
        booking = get_object_or_404(Booking, booking_id=booking_id)
        try:
            # Ensure proper casting and validation
            new_amount = float(request.POST.get('amount', 0))
            if new_amount > 0:
                booking.estimated_amount = new_amount
                booking.save()
                messages.success(request, f"Price updated to KES {new_amount:,.2f}")
            else:
                messages.error(request, "Amount must be greater than 0")
        except ValueError:
            messages.error(request, "Invalid amount format.")
    
    return redirect('admin_dashboard')


# ==================== ADMIN DELETE FUNCTION (NEW) ====================

@user_passes_test(is_admin)
def admin_delete_booking_view(request, booking_id):
    """
    Allows admin/staff to permanently delete ANY booking.
    """
    booking = get_object_or_404(Booking, booking_id=booking_id)

    if request.method == 'POST':
        booking_id_short = booking.get_short_id()
        booking.delete()
        
        messages.success(request, f" Booking ID {booking_id_short} permanently deleted by admin.")
        return redirect('admin_dashboard')
    
    # If a GET request somehow reaches this URL, redirect to dashboard.
    messages.error(request, "Deletion must be done via a POST request from the dashboard.")
    return redirect('admin_dashboard')


# ==================== M-PESA PAYMENT ====================
def initiate_payment(request, booking_id):
    """REAL M-Pesa STK Push — this will pop up on your phone!"""
    booking = get_object_or_404(Booking, booking_id=booking_id)

    # Only allow payment if pending
    if booking.status != 'pending':
        messages.error(request, "This booking has already been paid or cancelled.")
        return redirect('customer_dashboard')

    if request.method == 'POST':
        try:
            from core.mpesa.stk_push import initiate_stk_push
            
            phone = request.POST.get('phone', booking.phone).strip()
            amount = int(float(booking.estimated_amount))  # Daraja needs integer

            # CALL REAL DARAJA API
            response = initiate_stk_push(
                phone_number=phone,
                amount=amount,
                account_reference=str(booking.booking_id),
                transaction_desc=f"Payment for booking {booking.get_short_id()}"
            )

            if response.get('success'):
                # Create payment record
                Payment.objects.create(
                    booking=booking,
                    merchant_request_id=response['merchant_request_id'],
                    checkout_request_id=response['checkout_request_id'],
                    phone_number=phone,
                    amount=amount,
                    status='pending'
                )
                
                messages.success(
                    request, 
                    "STK Push sent! Check your phone and enter your M-Pesa PIN."
                )
            else:
                messages.error(
                    request, 
                    f"Payment failed: {response.get('error', 'Unknown error')}"
                )

            return redirect('customer_dashboard')
            
        except Exception as e:
            messages.error(request, f"Payment error: {str(e)}")
            return redirect('customer_dashboard')

    context = {'booking': booking}
    return render(request, 'payment.html', context)


@csrf_exempt
def mpesa_callback(request):
    """Receive M-Pesa callback and mark booking as paid"""
    if request.method == 'POST':
        try:
            from core.mpesa.callbacks import process_callback
            
            data = json.loads(request.body)
            
            # Process the callback
            result = process_callback(data)
            
            # Log for debugging
            print(f"M-Pesa Callback Result: {result}")
            
            return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})

        except Exception as e:
            print(f"Callback error: {e}")
            return JsonResponse({'ResultCode': 1, 'ResultDesc': str(e)})

    return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid request method'})