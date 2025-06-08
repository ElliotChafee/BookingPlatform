from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


from .models import Client, Post, Comment, SubmittedDogForm

# -------------------------------
# Client Profile Form (used by Admin)
# -------------------------------
class ClientForm(forms.ModelForm):
    email = forms.CharField(required=False)

    # Add the field with no initial queryset
    assigned_user = forms.ModelChoiceField(
        queryset=User.objects.filter(userprofile__is_client=True),
        required=False,
        label="Assign to User",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Client
        exclude = ['latitude', 'longitude']
        fields = [
            'owner_name', 'dog_name', 'email',
            'phone_primary', 'phone_secondary', 'address',
            'code_or_key', 'high_risk', 'time_window', 'walk_length',
            'category', 'instructions', 'profile_picture', 'assigned_user'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control'}),
            'time_window': forms.Select(attrs={'class': 'form-control'}),
            'high_risk': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'walk_length': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 30m or 1h'}),
            'instructions': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('request_user', None)
        super().__init__(*args, **kwargs)


    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if email.upper() == 'N/A':
            return 'N/A'
        elif email:
            try:
                validate_email(email)
            except ValidationError:
                raise ValidationError("Enter a valid email or 'N/A'.")
        return email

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
        fields = ['title', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4}),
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
    is_staff = forms.BooleanField(required=False, label="Give admin access?")

    class Meta:
        model = User
        fields = ("username", "is_staff", "password1", "password2")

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