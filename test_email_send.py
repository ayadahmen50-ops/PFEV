#!/usr/bin/env python
import os
import sys
import django

# Ajouter le répertoire iot_irrigation au chemin
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'iot_irrigation'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'iot_irrigation.settings')
django.setup()

from accounts.models import User, PasswordResetOTP
from django.core.mail import send_mail

# Créer ou récupérer un utilisateur de test
user, created = User.objects.get_or_create(
    email='test.smtp@example.com',
    defaults={
        'first_name': 'Test',
        'is_active': True,
        'role': 'TECHNICIAN'
    }
)

if created:
    user.set_password('test123456')
    user.save()
    print(f"✅ Utilisateur créé: {user.email}")
else:
    print(f"✅ Utilisateur existant: {user.email}")

# Générer un OTP
otp = PasswordResetOTP.generate_for_user(user)
print(f"✅ OTP généré: {otp.code}")

# Envoyer un email de test
try:
    send_mail(
        subject="Test Configuration SMTP - Code OTP",
        message=f"Bienvenue!\n\nVotre code OTP est: {otp.code}\n\nCe code est valable 10 minutes.",
        from_email="ayadahmen50@gmail.com",
        recipient_list=["test.smtp@example.com"],
        fail_silently=False,
    )
    print("✅ Email SMTP envoyé avec succès !")
    print(f"📧 Email envoyé à: test.smtp@example.com")
except Exception as e:
    print(f"❌ Erreur lors de l'envoi: {e}")
