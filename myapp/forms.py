from django import forms
from .models import Client, Post, Comment
from django.contrib.auth.models import User


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['name', 'email', 'phone', 'address', 'category', 'time_window', 'instructions']  # ✅ Added category
        widgets = {
            'category': forms.Select(choices=Client.CATEGORY_CHOICES, attrs={'class': 'form-control'}),  # ✅ Moved here
            'time_window': forms.Select(choices=Client.TIME_WINDOW_CHOICES, attrs={'class': 'form-control'}),
            'instructions': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Enter special instructions...'}),
        }


class AssignClientForm(forms.ModelForm):
    assigned_user = forms.ModelChoiceField(
        queryset=User.objects,
        required=True,
        label="Assign to User"
    )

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
