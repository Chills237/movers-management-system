from django.utils import timezone
from core.models import Payment, Booking


def process_callback(callback_data):
    """
    Process M-Pesa callback response
    
    Args:
        callback_data: JSON data from M-Pesa callback
        
    Returns:
        dict: Processing result
    """
    try:
        # Extract data from callback
        body = callback_data.get('Body', {})
        stk_callback = body.get('stkCallback', {})
        
        merchant_request_id = stk_callback.get('MerchantRequestID')
        checkout_request_id = stk_callback.get('CheckoutRequestID')
        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc')
        
        # Find the payment record
        try:
            payment = Payment.objects.get(
                checkout_request_id=checkout_request_id
            )
        except Payment.DoesNotExist:
            return {
                'success': False,
                'error': 'Payment record not found'
            }
        
        # Check result code
        if result_code == 0:
            # Payment successful
            callback_metadata = stk_callback.get('CallbackMetadata', {})
            items = callback_metadata.get('Item', [])
            
            # Extract payment details
            mpesa_receipt_number = None
            amount = None
            phone_number = None
            
            for item in items:
                name = item.get('Name')
                value = item.get('Value')
                
                if name == 'MpesaReceiptNumber':
                    mpesa_receipt_number = value
                elif name == 'Amount':
                    amount = value
                elif name == 'PhoneNumber':
                    phone_number = value
            
            # Update payment record
            payment.mark_as_success(mpesa_receipt_number)
            payment.result_desc = result_desc
            payment.save()
            
            # Update booking status
            booking = payment.booking
            booking.status = 'paid'
            booking.save()
            
            return {
                'success': True,
                'message': 'Payment processed successfully',
                'mpesa_receipt': mpesa_receipt_number
            }
            
        else:
            # Payment failed or cancelled
            payment.mark_as_failed(result_desc)
            
            return {
                'success': False,
                'message': 'Payment failed',
                'reason': result_desc
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': f'Error processing callback: {str(e)}'
        }


def query_stk_status(checkout_request_id):
    """
    Query the status of an STK Push transaction
    (Optional - for checking payment status manually)
    """
    # Implementation for querying transaction status
    # This is useful if callback doesn't arrive
    pass