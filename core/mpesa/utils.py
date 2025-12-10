import requests
import base64
from datetime import datetime
from django.conf import settings


def get_access_token():
    """
    Generate M-Pesa access token from Daraja API
    """
    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET
    
    # Create base64 encoded string
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    
    try:
        response = requests.get(
            api_url,
            auth=(consumer_key, consumer_secret)
        )
        response.raise_for_status()
        return response.json()['access_token']
    except Exception as e:
        print(f"Error getting access token: {e}")
        return None


def generate_password(shortcode, passkey, timestamp):
    """
    Generate M-Pesa password
    Format: base64(Shortcode + Passkey + Timestamp)
    """
    data_to_encode = f"{shortcode}{passkey}{timestamp}"
    encoded = base64.b64encode(data_to_encode.encode())
    return encoded.decode('utf-8')


def get_timestamp():
    """
    Generate timestamp in format: YYYYMMDDHHmmss
    """
    return datetime.now().strftime('%Y%m%d%H%M%S')


def format_phone_number(phone):
    """
    Format phone number to 254XXXXXXXXX
    """
    phone = str(phone).strip()
    
    # Remove any non-digit characters
    phone = ''.join(filter(str.isdigit, phone))
    
    # Handle different formats
    if phone.startswith('254'):
        return phone
    elif phone.startswith('0'):
        return '254' + phone[1:]
    elif phone.startswith('7') or phone.startswith('1'):
        return '254' + phone
    else:
        return phone