import requests
from django.conf import settings
from .utils import get_access_token, generate_password, get_timestamp, format_phone_number


def initiate_stk_push(phone_number, amount, account_reference, transaction_desc):
    """
    Initiate M-Pesa STK Push (Lipa Na M-Pesa Online)
    
    Args:
        phone_number: Customer phone number (254XXXXXXXXX)
        amount: Amount to charge
        account_reference: Booking ID or reference
        transaction_desc: Description of transaction
        
    Returns:
        dict: Response from M-Pesa API
    """
    # Get access token
    access_token = get_access_token()
    if not access_token:
        return {
            'success': False,
            'error': 'Failed to get access token'
        }
    
    # Format phone number
    phone_number = format_phone_number(phone_number)
    
    # Get settings
    shortcode = settings.MPESA_SHORTCODE
    passkey = settings.MPESA_PASSKEY
    callback_url = settings.MPESA_CALLBACK_URL
    
    # Generate password and timestamp
    timestamp = get_timestamp()
    password = generate_password(shortcode, passkey, timestamp)
    
    # API endpoint
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    # Request headers
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Request payload
    payload = {
        'BusinessShortCode': shortcode,
        'Password': password,
        'Timestamp': timestamp,
        'TransactionType': 'CustomerPayBillOnline',
        'Amount': int(amount),
        'PartyA': phone_number,
        'PartyB': shortcode,
        'PhoneNumber': phone_number,
        'CallBackURL': callback_url,
        'AccountReference': account_reference,
        'TransactionDesc': transaction_desc
    }
    
    try:
        # Make API request
        response = requests.post(
            api_url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        response_data = response.json()
        
        # Check if request was successful
        if response.status_code == 200 and response_data.get('ResponseCode') == '0':
            return {
                'success': True,
                'message': 'STK Push sent successfully',
                'merchant_request_id': response_data.get('MerchantRequestID'),
                'checkout_request_id': response_data.get('CheckoutRequestID'),
                'response_code': response_data.get('ResponseCode'),
                'response_description': response_data.get('ResponseDescription'),
                'customer_message': response_data.get('CustomerMessage')
            }
        else:
            return {
                'success': False,
                'error': response_data.get('errorMessage', 'STK Push failed'),
                'response_data': response_data
            }
            
    except requests.exceptions.Timeout:
        return {
            'success': False,
            'error': 'Request timeout. Please try again.'
        }
    except requests.exceptions.RequestException as e:
        return {
            'success': False,
            'error': f'Network error: {str(e)}'
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Unexpected error: {str(e)}'
        }