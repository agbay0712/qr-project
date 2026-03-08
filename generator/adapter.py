# generator/adapter.py

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter
from django.contrib.auth import get_user_model


def generate_username(email):
    """Generate a unique username from email. e.g. ivan@gmail.com → ivan"""
    User = get_user_model()
    base    = email.split('@')[0] if email else 'user'
    # Strip non-alphanumeric characters
    base    = ''.join(c for c in base if c.isalnum() or c == '_')
    base    = base[:40] or 'user'
    username = base
    counter  = 1
    while User.objects.filter(username=username).exists():
        username = f"{base}{counter}"
        counter += 1
    return username


class AccountAdapter(DefaultAccountAdapter):

    def is_open_for_signup(self, request):
        return True

    def populate_username(self, request, user):
        if not user.username:
            user.username = generate_username(getattr(user, 'email', '') or '')

    def save_user(self, request, user, form, commit=True):
        """Ensure username is always populated before saving."""
        if not user.username:
            user.username = generate_username(getattr(user, 'email', '') or '')
        user = super().save_user(request, user, form, commit=commit)
        return user


class SocialAccountAdapter(DefaultSocialAccountAdapter):

    def is_auto_signup_allowed(self, request, sociallogin):
        """Always skip the signup form for social logins."""
        return True

    def get_signup_form_initial_data(self, sociallogin):
        """Pre-fill any form data just in case form still shows."""
        data = super().get_signup_form_initial_data(sociallogin)
        user  = sociallogin.user
        email = getattr(user, 'email', '') or ''
        if not data.get('username'):
            data['username'] = generate_username(email)
        return data

    def pre_social_login(self, request, sociallogin):
        """
        Fires before login is completed.
        - If the Google email matches an existing user → connect and log them in.
        - If it's a new user → generate username so signup form is never needed.
        """
        from allauth.socialaccount.models import SocialAccount

        User  = get_user_model()
        email = sociallogin.account.extra_data.get('email', '')

        # Already has a social account linked — just make sure they're active
        if sociallogin.is_existing:
            user = sociallogin.user
            if not user.is_active:
                user.is_active   = True
                user.is_verified = True
                user.save()
            return

        # Try to find an existing user with same email
        if email:
            try:
                existing_user = User.objects.get(email=email)
                # Connect this Google account to the existing user
                sociallogin.connect(request, existing_user)
                if not existing_user.is_active:
                    existing_user.is_active   = True
                    existing_user.is_verified = True
                    existing_user.save()
                return
            except User.DoesNotExist:
                pass

        # Brand new user — pre-assign username so no form is needed
        if not sociallogin.user.username:
            sociallogin.user.username = generate_username(email)

    def save_user(self, request, sociallogin, form=None):
        """Save the new Google user with is_active and is_verified set."""
        user = sociallogin.user

        # Ensure username is set
        if not user.username:
            email = getattr(user, 'email', '') or ''
            user.username = generate_username(email)

        user = super().save_user(request, sociallogin, form)

        # Activate — Google already verified the email
        user.is_active   = True
        user.is_verified = True
        user.save()
        return user