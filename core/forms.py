from django import forms
from django.core.validators import RegexValidator
from .models import Quote, Booking

class ContactForm(forms.Form):
    """Contact form for sending emails to admin"""
    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your Name'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'your.email@example.com'
        })
    )
    phone = forms.CharField(
        max_length=15,
        validators=[RegexValidator(
            regex=r'^254[0-9]{9}$',
            message='Phone number must be in format: 254XXXXXXXXX'
        )],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '254712345678'
        })
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Subject'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Your message...',
            'rows': 5
        })
    )


class QuoteCalculatorForm(forms.ModelForm):
    """Quote calculator form"""
    class Meta:
        model = Quote
        fields = ['house_size', 'distance', 'floor_level', 'name', 'email', 'phone']
        widgets = {
            'house_size': forms.Select(attrs={
                'class': 'form-control',
                'required': True
            }, choices=[
                ('', 'Select house size'),
                ('studio', 'Studio Apartment'),
                ('1-bedroom', '1 Bedroom'),
                ('2-bedroom', '2 Bedroom'),
                ('3-bedroom', '3 Bedroom'),
                ('4-bedroom', '4+ Bedroom'),
                ('office', 'Office/Commercial'),
            ]),
            'distance': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Distance in KM',
                'min': '1',
                'required': True
            }),
            'floor_level': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Floor number',
                'min': '0',
                'required': True
            }),
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'your.email@example.com'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '254712345678'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # If user is logged in, make contact fields optional
        if user and user.is_authenticated:
            self.fields['name'].required = False
            self.fields['email'].required = False
            self.fields['phone'].required = False
        else:
            # For anonymous users, require contact info
            self.fields['name'].required = True
            self.fields['email'].required = True
            self.fields['phone'].required = True
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and not phone.startswith('254'):
            raise forms.ValidationError('Phone number must start with 254')
        return phone


class BookingForm(forms.ModelForm):
    """Booking form for converting quotes to bookings"""
    class Meta:
        model = Booking
        fields = ['move_date', 'from_location', 'to_location', 'message']
        widgets = {
            'move_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local',
                'required': True
            }),
            'from_location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Moving from (address)',
                'required': True
            }),
            'to_location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Moving to (address)',
                'required': True
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Additional details (special items, access notes, etc.)',
                'rows': 4
            }),
        }


# ==================== EXISTING FORMS ====================
class SimpleContactForm(forms.Form):
    """Simple contact form from homepage"""
    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your Name'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'your.email@example.com'
        })
    )
    phone = forms.CharField(
        max_length=15,
        validators=[RegexValidator(
            regex=r'^254[0-9]{9}$',
            message='Phone number must be in format: 254XXXXXXXXX'
        )],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '254712345678'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Tell us about your move...',
            'rows': 4
        })
    )


class BookingForm(forms.ModelForm):
    """Detailed booking form"""
    class Meta:
        model = Booking
        fields = [
            'name', 'email', 'phone', 'move_date', 'house_size',
            'from_location', 'to_location', 'distance', 'floor_level', 'message'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '254XXXXXXXXX'}),
            'move_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'house_size': forms.Select(attrs={'class': 'form-control'}),
            'from_location': forms.TextInput(attrs={'class': 'form-control'}),
            'to_location': forms.TextInput(attrs={'class': 'form-control'}),
            'distance': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'floor_level': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


# ==================== NEW FORMS FOR QUOTE WORKFLOW ====================
class ContactForm(forms.Form):
    """Contact form for sending emails to admin (Step 1)"""
    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your Name'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'your.email@example.com'
        })
    )
    phone = forms.CharField(
        max_length=15,
        validators=[RegexValidator(
            regex=r'^254[0-9]{9}$',
            message='Phone number must be in format: 254XXXXXXXXX'
        )],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '254712345678'
        })
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Subject'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Your message...',
            'rows': 5
        })
    )


class QuoteCalculatorForm(forms.ModelForm):
    """Quote calculator form (Step 2)"""
    class Meta:
        model = Quote
        fields = ['house_size', 'distance', 'floor_level', 'name', 'email', 'phone']
        widgets = {
            'house_size': forms.Select(attrs={
                'class': 'form-control',
                'required': True
            }, choices=[
                ('', 'Select house size'),
                ('studio', 'Studio Apartment'),
                ('1-bedroom', '1 Bedroom'),
                ('2-bedroom', '2 Bedroom'),
                ('3-bedroom', '3 Bedroom'),
                ('4-bedroom', '4+ Bedroom'),
                ('office', 'Office/Commercial'),
            ]),
            'distance': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Distance in KM',
                'min': '1',
                'required': True
            }),
            'floor_level': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Floor number',
                'min': '0',
                'required': True
            }),
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'your.email@example.com'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '254712345678'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # If user is logged in, make contact fields optional
        if user and user.is_authenticated:
            self.fields['name'].required = False
            self.fields['email'].required = False
            self.fields['phone'].required = False
        else:
            # For anonymous users, require contact info
            self.fields['name'].required = True
            self.fields['email'].required = True
            self.fields['phone'].required = True
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and not phone.startswith('254'):
            raise forms.ValidationError('Phone number must start with 254')
        return phone