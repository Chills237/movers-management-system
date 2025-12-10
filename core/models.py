from django.db import models
from django.utils import timezone
import uuid
from django.contrib.auth.models import User


class Quote(models.Model):
    """
    Stores quote requests before they become bookings
    Allows anonymous users to get quotes and converts to booking after login
    """
    # Unique identifier
    quote_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique quote reference"
    )
    
    # Link to user (nullable for anonymous quotes)
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quotes'
    )
    
    # Customer Information (for anonymous quotes)
    name = models.CharField(max_length=200, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=15, blank=True, default='')
    
    # Quote Details
    house_size = models.CharField(max_length=20, blank=True)
    distance = models.IntegerField(null=True, blank=True, help_text="Distance in kilometers")
    floor_level = models.IntegerField(null=True, blank=True, help_text="Floor level")
    
    # Calculated amount
    estimated_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text="Calculated quote amount in KES"
    )
    
    # Status
    is_converted = models.BooleanField(
        default=False,
        help_text="Whether this quote has been converted to a booking"
    )
    converted_booking = models.ForeignKey(
        'Booking',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='source_quote'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Quote'
        verbose_name_plural = 'Quotes'
    
    def __str__(self):
        return f"Quote {self.get_short_id()} - KES {self.estimated_amount}"
    
    def get_short_id(self):
        """Returns first 8 characters of quote ID for display"""
        return str(self.quote_id)[:8].upper()


class Booking(models.Model):
    """
    Stores customer booking information for moving services
    """
    STATUS_CHOICES = [
        ('pending', 'Pending Payment'),
        ('paid', 'Paid'),
        ('confirmed', 'Confirmed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    HOUSE_SIZE_CHOICES = [
        ('studio', 'Studio Apartment'),
        ('1-bedroom', '1 Bedroom'),
        ('2-bedroom', '2 Bedroom'),
        ('3-bedroom', '3 Bedroom'),
        ('4-bedroom', '4+ Bedroom'),
        ('office', 'Office/Commercial'),
    ]

    # Link bookings to users
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings'
    )
    
    # Unique identifier
    booking_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique booking reference"
    )
    
    # Customer Information
    name = models.CharField(max_length=200, help_text="Customer full name", blank=True, default='')
    email = models.EmailField(help_text="Customer email address", blank=True, default='')
    phone = models.CharField(
        max_length=15,
        help_text="Phone number in format 254XXXXXXXXX",
        blank=True,
        default=''
    )
    
    # Booking Details
    message = models.TextField(
        help_text="Moving details: from where, to where, items, etc.",
        blank=True
    )
    
    # Detailed booking fields (optional)
    move_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Preferred moving date"
    )
    house_size = models.CharField(
        max_length=20,
        choices=HOUSE_SIZE_CHOICES,
        null=True,
        blank=True,
        help_text="Size of property"
    )
    from_location = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        help_text="Moving from address"
    )
    to_location = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        help_text="Moving to address"
    )
    distance = models.IntegerField(
        null=True,
        blank=True,
        help_text="Distance in kilometers"
    )
    floor_level = models.IntegerField(
        null=True,
        blank=True,
        help_text="Floor level of current location"
    )
    
    # Status and Pricing
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current booking status"
    )
    estimated_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=5000.00,
        help_text="Estimated cost in KES"
    )
    final_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Final agreed amount in KES"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # SMS Notifications
    sms_sent = models.BooleanField(default=False)
    sms_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
    
    def __str__(self):
        return f"{self.name} - {self.booking_id} ({self.status})"
    
    def get_short_id(self):
        """Returns first 8 characters of booking ID for display"""
        return str(self.booking_id)[:8].upper()
    
    def is_paid(self):
        """Check if booking has been paid"""
        return self.status in ['paid', 'confirmed', 'in_progress', 'completed']


class Payment(models.Model):
    """
    Stores M-Pesa payment transaction details
    """
    PAYMENT_STATUS = [
        ('initiated', 'Payment Initiated'),
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Link to booking
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    
    # M-Pesa Transaction Details
    merchant_request_id = models.CharField(
        max_length=100,
        unique=True,
        help_text="Daraja API Merchant Request ID"
    )
    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        help_text="Daraja API Checkout Request ID"
    )
    mpesa_receipt_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="M-Pesa transaction confirmation code"
    )
    
    # Payment Information
    phone_number = models.CharField(
        max_length=15,
        help_text="Phone number used for payment"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Amount paid in KES"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='initiated'
    )
    result_desc = models.TextField(
        blank=True,
        null=True,
        help_text="Payment result description from M-Pesa"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
    
    def __str__(self):
        return f"Payment {self.mpesa_receipt_number or self.checkout_request_id} - {self.status}"
    
    def mark_as_success(self, receipt_number):
        """Mark payment as successful"""
        self.status = 'success'
        self.mpesa_receipt_number = receipt_number
        self.completed_at = timezone.now()
        self.save()
        
        # Update booking status
        self.booking.status = 'paid'
        self.booking.save()
    
    def mark_as_failed(self, reason):
        """Mark payment as failed"""
        self.status = 'failed'
        self.result_desc = reason
        self.save()


class AdminNote(models.Model):
    """
    Stores admin notes/comments for bookings
    """
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    note = models.TextField(help_text="Admin note or comment")
    created_by = models.CharField(
        max_length=100,
        default='Admin',
        help_text="Admin username"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Admin Note'
        verbose_name_plural = 'Admin Notes'
    
    def __str__(self):
        return f"Note for {self.booking.booking_id} by {self.created_by}"