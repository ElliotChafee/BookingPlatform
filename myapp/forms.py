# forms.py
from django import forms
from .models import Client, Post, Comment
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

class ClientForm(forms.ModelForm):
    email = forms.CharField(required=False)  # allow N/A
    address = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))  # one-line input

    from django import forms
    from .models import Client

from django import forms
from .models import Client

from django import forms
from .models import Client

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = [
            'owner_name', 'dog_name', 'email',
            'phone_primary', 'phone_secondary', 'address',
            'code_or_key', 'high_risk', 'time_window', 'walk_length',
            'category', 'instructions', 'profile_picture'
        ]
        widgets = {
            'category': forms.Select(choices=Client.CATEGORY_CHOICES, attrs={'class': 'form-control'}),
            'time_window': forms.Select(choices=Client.TIME_WINDOW_CHOICES, attrs={'class': 'form-control'}),
            'high_risk': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'walk_length': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 30m or 1h'}),
            'instructions': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }


    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if email.upper() == 'N/A':
            return 'N/A'
        elif email:  # validate if not blank
            try:
                validate_email(email)
            except ValidationError:
                raise forms.ValidationError("Enter a valid email or 'N/A'.")
        return email

class AssignClientForm(forms.ModelForm):
    assigned_user = forms.ModelChoiceField(queryset=User.objects, required=True, label="Assign to User")

    class Meta:
        model = Client
        fields = ['assigned_user']

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'body', 'image']

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class WorkerCreationForm(UserCreationForm):
    is_staff = forms.BooleanField(required=False, label="Give admin access?")

    class Meta:
        model = User
        fields = ("username", "is_staff", "password1", "password2")
