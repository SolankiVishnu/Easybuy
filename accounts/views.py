from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
import random


def register(request):
    if request.user.is_authenticated:
        return redirect('core:home')
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'accounts/register.html')

        username = email.split('@')[0]
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        login(request, user)
        messages.success(request, f'Welcome to EasyBuy, {first_name}! 🎉')
        return redirect('core:home')

    return render(request, 'accounts/register.html')


def user_login(request):
    if request.user.is_authenticated:
        return redirect('core:home')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(request, username=user_obj.username, password=password)
            if user:
                login(request, user)
                next_url = request.GET.get('next', 'core:home')
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid credentials.')
        except User.DoesNotExist:
            messages.error(request, 'No account found with this email.')
    return render(request, 'accounts/login.html')


def user_logout(request):
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('core:home')


@login_required
def profile(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '').strip()
        user.last_name = request.POST.get('last_name', '').strip()
        user.email = request.POST.get('email', '').strip()
        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('accounts:profile')

    from orders.models import Order, Address
    orders = Order.objects.filter(user=request.user).count()
    addresses = request.user.addresses.all()
    wishlist_count = request.user.wishlist.count()

    return render(request, 'accounts/profile.html', {
        'orders_count': orders,
        'addresses': addresses,
        'wishlist_count': wishlist_count,
    })


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password updated successfully!')
            return redirect('accounts:profile')
        else:
            for error in form.errors.values():
                messages.error(request, error[0])
    return redirect('accounts:profile')


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        try:
            user = User.objects.get(email=email)
            # In production, send actual email with reset link
            otp = random.randint(100000, 999999)
            request.session['reset_otp'] = str(otp)
            request.session['reset_email'] = email
            messages.success(request, f'OTP sent to {email}. (Demo OTP: {otp})')
            return redirect('accounts:verify_otp')
        except User.DoesNotExist:
            messages.error(request, 'No account found.')
    return render(request, 'accounts/forgot_password.html')


def verify_otp(request):
    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()
        if otp == request.session.get('reset_otp'):
            request.session['otp_verified'] = True
            return redirect('accounts:reset_password')
        messages.error(request, 'Invalid OTP.')
    return render(request, 'accounts/verify_otp.html')


def reset_password(request):
    if not request.session.get('otp_verified'):
        return redirect('accounts:forgot_password')
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm = request.POST.get('confirm_password')
        if password != confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/reset_password.html')
        email = request.session.get('reset_email')
        user = User.objects.get(email=email)
        user.set_password(password)
        user.save()
        del request.session['reset_otp']
        del request.session['otp_verified']
        messages.success(request, 'Password reset successfully! Please login.')
        return redirect('accounts:login')
    return render(request, 'accounts/reset_password.html')
