from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from . import views

app_name = 'users'


def form(view, title, button, **kwargs):
    return view.as_view(
        template_name='users/form.html',
        extra_context={'title': title, 'button': button}, **kwargs,
    )


def message(view, title, message, **kwargs):
    return view.as_view(
        template_name='users/message.html',
        extra_context={'title': title, 'message': message}, **kwargs,
    )


urlpatterns = [
    path('signup/', views.SignupView.as_view(), name='signup'),
    path('signup/done/', message(
        TemplateView, 'Регистрация завершена', 'Теперь можно войти на сайт.',
    ), name='signup_done'),
    path('login/', form(auth.LoginView, 'Вход', 'Войти'), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileUpdateView.as_view(),
         name='profile_edit'),
    path('password/change/', form(
        auth.PasswordChangeView, 'Смена пароля', 'Сохранить пароль',
        success_url=reverse_lazy('users:password_change_done'),
    ), name='password_change'),
    path('password/change/done/', message(
        auth.PasswordChangeDoneView, 'Пароль изменён',
        'Новый пароль сохранён.',
    ), name='password_change_done'),
    path('password/reset/', form(
        auth.PasswordResetView, 'Восстановление пароля', 'Отправить письмо',
        email_template_name='users/password_reset_email.txt',
        subject_template_name='users/password_reset_subject.txt',
        success_url=reverse_lazy('users:password_reset_done'),
    ), name='password_reset'),
    path('password/reset/done/', message(
        auth.PasswordResetDoneView, 'Запрос принят',
        'Если адрес привязан к активной учётной записи, письмо отправлено.',
    ), name='password_reset_done'),
    path('password/reset/<uidb64>/<token>/', form(
        auth.PasswordResetConfirmView, 'Новый пароль', 'Сохранить пароль',
        success_url=reverse_lazy('users:password_reset_complete'),
    ), name='password_reset_confirm'),
    path('password/reset/complete/', message(
        auth.PasswordResetCompleteView, 'Пароль восстановлен',
        'Войдите на сайт с новым паролем.',
    ), name='password_reset_complete'),
]
