#!/usr/bin/env python
"""
Test complet du système OTP avec envoi d'email SMTP réel
"""
import os
import sys
import django

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'iot_irrigation'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'iot_irrigation.settings')
django.setup()

from accounts.models import User, PasswordResetOTP
from django.core.mail import send_mail
from django.conf import settings

print("=" * 70)
print("TEST COMPLET: Configuration SMTP et Système OTP")
print("=" * 70)

# 1. Vérifier la configuration SMTP
print("\n✓ Configuration SMTP actuelle:")
print(f"  EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
print(f"  EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
print(f"  DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")

# 2. Créer ou récupérer l'utilisateur de test
user, created = User.objects.get_or_create(
    email='otp.test@example.com',
    defaults={
        'first_name': 'OTP',
        'last_name': 'Test',
        'is_active': True,
        'role': 'TECHNICIAN'
    }
)
if created:
    user.set_password('test123456')
    user.save()
print(f"\n✓ Utilisateur test: {user.email}")

# 3. Générer un OTP
otp = PasswordResetOTP.generate_for_user(user)
print(f"✓ Code OTP généré: {otp.code}")
print(f"✓ Expire à: {otp.expires_at}")

# 4. Envoyer l'email d'authentification OTP
try:
    send_mail(
        subject="Réinitialisation IoT Irrigation - Code OTP",
        message=(
            f"Bonjour {user.first_name},\n\n"
            f"Votre code de réinitialisation est:\n\n"
            f"    {otp.code}\n\n"
            f"Valable 10 minutes.\n"
            f"— IoT Irrigation Team"
        ),
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[user.email],
        fail_silently=False,
    )
    print(f"\n✓ Email OTP envoyé avec succès à: {user.email}")
    print(f"  Sujet: Réinitialisation IoT Irrigation - Code OTP")
    print(f"  Code dans le message: {otp.code}")
except Exception as e:
    print(f"\n✗ Erreur lors de l'envoi: {e}")
    sys.exit(1)

# 5. Vérifier que l'OTP peut être validé
otp_check = PasswordResetOTP.objects.filter(user=user, code=otp.code, is_used=False).first()
if otp_check and otp_check.is_valid:
    print(f"\n✓ OTP validé avec succès")
else:
    print(f"\n✗ OTP invalide ou expiré")
    sys.exit(1)

print("\n" + "=" * 70)
print("✅ TEST RÉUSSI - Système SMTP et OTP fonctionnels!")
print("=" * 70)
