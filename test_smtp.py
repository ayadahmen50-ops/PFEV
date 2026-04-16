import smtplib
import os
from dotenv import load_dotenv

load_dotenv('iot_irrigation/.env')

host = os.getenv('EMAIL_HOST')
port = int(os.getenv('EMAIL_PORT'))
use_tls = os.getenv('EMAIL_USE_TLS') == 'True'
user = os.getenv('EMAIL_HOST_USER')
password = os.getenv('EMAIL_HOST_PASSWORD')

try:
    print("Connexion au serveur SMTP...")
    server = smtplib.SMTP(host, port, timeout=5)
    if use_tls:
        server.starttls()
    print("✅ Connexion TLS établie")
    
    print(f"Authentification avec {user}...")
    server.login(user, password)
    print("✅ Authentification réussie")
    
    server.quit()
    print("✅ Configuration SMTP validée avec succès !")
except Exception as e:
    print(f"❌ Erreur: {e}")
