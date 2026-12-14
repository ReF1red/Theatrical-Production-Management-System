from email import policy
from email.parser import BytesParser
import re
from urllib.parse import urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
from django.urls import reverse

pytestmark = pytest.mark.django_db

PASSWORD = 'Velvet-Stage-62-notes'
NEW_PASSWORD = 'Dress-Rehearsal-71'


@pytest.fixture
def signup_data():
    return {
        'username': 'new_actor', 'email': 'new_actor@example.com',
        'password1': PASSWORD, 'password2': PASSWORD,
    }


def test_register_uses_custom_model_and_hashes_password(client, signup_data):
    response = client.post(reverse('users:signup'), signup_data, follow=True)
    assert response.redirect_chain == [(reverse('users:signup_done'), 302)]
    assert 'Регистрация завершена' in response.content.decode()
    user_class = get_user_model()
    assert issubclass(user_class, AbstractUser)
    assert user_class._meta.label == 'users.User'
    user = user_class.objects.get(username=signup_data['username'])
    assert user.email == signup_data['email']
    assert user.password != PASSWORD
    assert user.check_password(PASSWORD)


@pytest.mark.parametrize(('field', 'value', 'error_field'), [
    ('username', 'owner', 'username'),
    ('email', 'OWNER@example.com', 'email'),
    ('email', 'wrong', 'email'),
    ('password2', 'different', 'password2'),
])
def test_signup_rejects_bad_fields(
    client, owner, signup_data, field, value, error_field,
):
    signup_data[field] = value
    response = client.post(reverse('users:signup'), signup_data)
    assert error_field in response.context['form'].errors
    assert get_user_model().objects.count() == 1


def test_login_next_and_logout(client, owner):
    owner.set_password(PASSWORD)
    owner.save()
    bookings = reverse('reservations:bookings')
    login = reverse('users:login')
    assert client.get(bookings).url == f'{login}?next={bookings}'

    response = client.post(login, {
        'username': owner.username, 'password': 'wrong',
    })
    assert response.context['form'].non_field_errors()
    assert '_auth_user_id' not in client.session

    response = client.post(login, {
        'username': owner.username, 'password': PASSWORD, 'next': bookings,
    }, follow=True)
    assert response.redirect_chain == [(bookings, 302)]
    assert response.wsgi_request.user == owner
    assert 'Выйти' in response.content.decode()
    assert client.get(reverse('users:logout')).status_code == 405
    response = client.post(reverse('users:logout'), follow=True)
    assert response.redirect_chain == [(reverse('homepage:index'), 302)]
    assert 'Регистрация' in response.content.decode()
    assert not response.wsgi_request.user.is_authenticated


def test_profile_can_change_only_own_allowed_fields(
    owner_client, owner, other_user,
):
    profile = reverse('users:profile')
    edit = reverse('users:profile_edit')
    assert owner.email in owner_client.get(profile).content.decode()
    response = owner_client.post(edit, {
        'first_name': 'Анна', 'last_name': 'Лебедева',
        'email': 'anna@example.com', 'username': 'changed',
        'id': other_user.pk, 'is_staff': 'on',
    }, follow=True)
    assert response.redirect_chain == [(profile, 302)]
    assert 'Анна Лебедева' in response.content.decode()

    owner.refresh_from_db()
    other_user.refresh_from_db()
    assert owner.email == 'anna@example.com'
    assert owner.username == 'owner'
    assert not owner.is_staff
    assert other_user.email == 'viewer@example.com'

    duplicate = owner_client.post(edit, {'email': 'VIEWER@example.com'})
    assert 'email' in duplicate.context['form'].errors


def test_password_change_preserves_session(owner_client, owner):
    owner.set_password(PASSWORD)
    owner.save()
    owner_client.force_login(owner)
    response = owner_client.post(reverse('users:password_change'), {
        'old_password': PASSWORD, 'new_password1': NEW_PASSWORD,
        'new_password2': NEW_PASSWORD,
    }, follow=True)
    assert response.redirect_chain == [
        (reverse('users:password_change_done'), 302),
    ]
    assert response.wsgi_request.user == owner
    owner.refresh_from_db()
    assert owner.check_password(NEW_PASSWORD)
    assert not owner.check_password(PASSWORD)


def test_file_password_reset_and_single_use_link(
    client, owner, settings, tmp_path,
):
    owner.set_password(PASSWORD)
    owner.save()
    settings.EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    settings.EMAIL_FILE_PATH = tmp_path
    reset = reverse('users:password_reset')
    response = client.post(reset, {'email': owner.email})
    assert response.url == reverse('users:password_reset_done')
    email_file, = tmp_path.iterdir()
    with email_file.open('rb') as message_file:
        message = BytesParser(policy=policy.default).parse(message_file)
    assert message['To'] == owner.email
    link = re.search(r'https?://\S+', message.get_content()).group()
    confirm = urlsplit(link).path
    response = client.get(confirm)
    assert response.url.endswith('/set-password/')
    response = client.post(response.url, {
        'new_password1': NEW_PASSWORD, 'new_password2': NEW_PASSWORD,
    })
    assert response.url == reverse('users:password_reset_complete')
    owner.refresh_from_db()
    assert owner.check_password(NEW_PASSWORD)
    assert not client.get(confirm).context['validlink']

    assert client.post(reset, {'email': 'missing@example.com'}).url == (
        reverse('users:password_reset_done')
    )
    assert list(tmp_path.iterdir()) == [email_file]
