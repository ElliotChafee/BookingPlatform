from django import forms
from .models import Tag
from django.db import models
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
import secrets
import string


from .models import Client, Post, Comment, SubmittedDogForm

# -------------------------------
# Client Profile Form (used by Admin)
# -------------------------------
class ClientForm(forms.ModelForm):
    email = forms.CharField(required=False)

    users = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(userprofile__is_client=True),
        required=False,
        label="Assign to User(s)",
        widget=forms.SelectMultiple(attrs={'class': 'form-control'})
    )

    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = Client
        exclude = ['latitude', 'longitude']

        fields = [
            'name',
            'dog_name',
            'category',
            'google_doc_id',
            'users',
            'num_dogs',
            'address',
            'tags'

        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control'}),
            'time_window': forms.Select(attrs={'class': 'form-control'}),
            'walk_length': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 30m or 1h'}),
            'instructions': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'num_dogs': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'step': 1,
                'placeholder': '1'
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('request_user', None)
        super().__init__(*args, **kwargs)
        self.fields['users'].queryset = User.objects.filter(userprofile__is_client=True).order_by('-date_joined')



from django import forms
from django.contrib.auth.password_validation import validate_password

class ForcedPasswordResetForm(forms.Form):
    new_password = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput,
        validators=[validate_password]
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput
    )

    def clean(self):
        cleaned_data = super().clean()
        new = cleaned_data.get("new_password")
        confirm = cleaned_data.get("confirm_password")

        if new and confirm and new != confirm:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data


# -------------------------------
# Admin Assigns a Client to a User
# -------------------------------
class AssignClientForm(forms.ModelForm):
    assigned_user = forms.ModelChoiceField(
        queryset=User.objects.filter(userprofile__is_worker=True),
        label="Assign to Worker"
    )
    class Meta:
        model = Client
        fields = ['assigned_user']

# -------------------------------
# Blog Post Form
# -------------------------------
class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'body', 'image']

from django import forms
from .models import Client, ClientAlert

class ClientAlertForm(forms.ModelForm):
    class Meta:
        model = ClientAlert
        fields = ['title', 'message', 'tags']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4}),
            'tags': forms.CheckboxSelectMultiple
        }



# -------------------------------
# Blog Comment Form
# -------------------------------
class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']

# -------------------------------
# Worker Account Creation Form
# -------------------------------
class WorkerCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(required=False)
    is_staff = forms.BooleanField(required=False, label="Give admin access?")

    class Meta:
        model = User
        fields = ("username", "email", "phone_number", "is_staff", "password1", "password2")

class ClientUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        # Always generate a password
        generated_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
        user.set_password(generated_password)
        user.generated_password = generated_password  # Save to instance for later access
        if commit:
            user.save()
        return user



# -------------------------------
# Form for Clients to Upload Their Dog Contract
# -------------------------------
class SubmittedDogFormUploadForm(forms.ModelForm):
    class Meta:
        model = SubmittedDogForm
        fields = ['uploaded_file']

# -------------------------------
# Admin UI: Assign a User to a Client Profile
# -------------------------------

class AssignUserToClientForm(forms.Form):
    client = forms.ModelChoiceField(
        queryset=Client.objects.all(),
        label="Select Dog Profile",
        widget=forms.Select(attrs={'class': 'form-control select2'})
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.filter(userprofile__is_client=True),
        label="Assign to Client"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].label_from_instance = lambda obj: f"{obj.dog_name or obj.name}"
        self.fields['user'].label_from_instance = lambda user: f"{user.get_full_name()} ({user.username})"


