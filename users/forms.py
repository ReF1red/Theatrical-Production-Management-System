from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class ProfileFieldsMixin:
    def clean_email(self):
        email = self.cleaned_data['email']
        duplicate = User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk,
        )
        if duplicate.exists():
            raise forms.ValidationError('Эта почта уже используется.')
        return email


class SignupForm(ProfileFieldsMixin, UserCreationForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')


class ProfileForm(ProfileFieldsMixin, forms.ModelForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
