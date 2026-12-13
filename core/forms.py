from django import forms
from .models import FoodPost

class FoodPostForm(forms.ModelForm):
    class Meta:
        model = FoodPost
        fields = ['food_name', 'quantity_value', 'quantity_unit', 'location', 'description']
        widgets = {
            'food_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Cooked rice'}),
            'quantity_value': forms.NumberInput(attrs={'class': 'form-control', 'min': '0.01', 'step': '0.01', 'placeholder': 'Enter quantity'}),
            'quantity_unit': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Pickup address'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_quantity_value(self):
        value = self.cleaned_data['quantity_value']
        if value is None or value <= 0:
            raise forms.ValidationError('Enter a quantity greater than zero.')
        return value

    def save(self, commit=True):
        food = super().save(commit=False)
        # Preserve the human-readable quantity used by existing pages and records.
        value = self.cleaned_data['quantity_value']
        unit = self.cleaned_data['quantity_unit']
        food.quantity = f'{value.normalize():f} {unit}'
        if commit:
            food.save()
            self.save_m2m()
        return food

from .models import HungerReport


class HungerReportForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['evidence_photo'].required = True

    class Meta:
        model = HungerReport
        fields = [
            'reporter_name', 'reporter_phone', 'location', 'latitude',
            'longitude', 'people_count', 'food_needed', 'urgency', 'evidence_photo'
        ]
        widgets = {
            'reporter_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your name (optional)'}),
            'reporter_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number (optional; kept private)'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Area, landmark, village or full address'}),
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
            'people_count': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'placeholder': 'Approximate number of people'}),
            'food_needed': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe the food requirement, timing or other useful details'}),
            'urgency': forms.Select(attrs={'class': 'form-select'}),
            'evidence_photo': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*', 'capture': 'environment'}),
        }

    def clean_evidence_photo(self):
        photo = self.cleaned_data.get('evidence_photo')
        if photo and photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Photo must be 5 MB or smaller.')
        if photo and photo.content_type not in ('image/jpeg', 'image/png', 'image/webp'):
            raise forms.ValidationError('Upload a JPG, PNG or WEBP image.')
        return photo

    def clean_people_count(self):
        count = self.cleaned_data['people_count']
        if count < 1 or count > 100000:
            raise forms.ValidationError('Enter a number between 1 and 100,000.')
        return count

    def clean(self):
        cleaned = super().clean()
        lat, lng = cleaned.get('latitude'), cleaned.get('longitude')
        if (lat is None) != (lng is None):
            raise forms.ValidationError('Please select both map coordinates, or leave both blank.')
        return cleaned


from .models import Organization


class OrganizationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = [
            'name', 'organization_type', 'contact_person', 'phone',
            'email', 'address', 'latitude', 'longitude', 'description'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'organization_type': forms.Select(attrs={'class': 'form-select'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean(self):
        cleaned = super().clean()
        lat, lng = cleaned.get('latitude'), cleaned.get('longitude')
        if (lat is None) != (lng is None):
            raise forms.ValidationError('Select both map coordinates or leave both blank.')
        return cleaned
