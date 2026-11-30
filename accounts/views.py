import shutil
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    UserLoginForm,
    UserProfileForm,
    UserRegistrationForm,
    UserUpdateForm,
)
from .models import UserProfile


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully. Welcome to DeepRecover AI!')
            return redirect('dashboard:home')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form, 'hide_sidebar': True})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('dashboard:home')
    else:
        form = UserLoginForm(request)

    return render(request, 'accounts/login.html', {'form': form, 'hide_sidebar': True})


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out safely.')
    return redirect('accounts:login')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your settings and preferences have been saved.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)

    temp_dir = Path(settings.MEDIA_ROOT) / 'temp' / f'user_{request.user.id}'
    temp_size_bytes = sum(f.stat().st_size for f in temp_dir.rglob('*') if f.is_file()) if temp_dir.exists() else 0

    return render(
        request,
        'accounts/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'temp_size_kb': round(temp_size_bytes / 1024, 1),
        },
    )


@login_required
@require_POST
def clear_temp_files_view(request):
    temp_dir = Path(settings.MEDIA_ROOT) / 'temp' / f'user_{request.user.id}'
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
    messages.success(request, 'Temporary application files for your account have been cleared.')
    return redirect('accounts:profile')
