from django.db.models.signals import post_save # type: ignore
from django.dispatch import receiver # type: ignore
from django.contrib.auth.models import User # type: ignore
from django.core.mail import send_mail # type: ignore
from .models import Staff
from accounts.models import Profiles # pyright: ignore[reportMissingImports]

def send_login_credentials_email(user, staff, password):
    """
    Envoie les coordonnées de connexion à l'utilisateur par email.
    """
    subject = 'Bienvenue sur While Health - Vos identifiants de connexion'
    
    # Message en HTML
    html_message = f"""
    <html>
        <body style="font-family: Arial, sans-serif;">
            <h2>Bienvenue sur While Health!</h2>
            <p>Bonjour <strong>{staff.first_name} {staff.last_name}</strong>,</p>
            <p>Vos identifiants de connexion ont été créés avec succès. Veuillez trouver ci-dessous vos coordonnées de connexion:</p>
            <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <p><strong>Nom d'utilisateur:</strong> {user.username}</p>
                <p><strong>Mot de passe:</strong> {password}</p>
                <p><strong>Email:</strong> {user.email}</p>
            </div>
            <p><strong>Veuillez changer votre mot de passe lors de votre première connexion.</strong></p>
            <p>Cordialement,<br>L'équipe While Health</p>
        </body>
    </html>
    """
    
    # Message en texte brut
    text_message = f"""
    Bienvenue sur While Health!
    
    Bonjour {staff.first_name} {staff.last_name},
    
    Vos identifiants de connexion ont été créés avec succès:
    
    Nom d'utilisateur: {user.username}
    Mot de passe: {password}
    Email: {user.email}
    
    Veuillez changer votre mot de passe lors de votre première connexion.
    
    Cordialement,
    L'équipe While Health
    """
    
    try:
        send_mail(
            subject=subject,
            message=text_message,
            from_email=None,  # Utilisera DEFAULT_FROM_EMAIL
            recipient_list=[staff.email],
            html_message=html_message,
            fail_silently=False,
        )
        print(f"Email de connexion envoyé à {staff.email}")
    except Exception as e:
        print(f"Erreur lors de l'envoi de l'email à {staff.email}: {e}")

@receiver(post_save, sender=Staff)
def create_user_profile_for_staff(sender, instance, created, **kwargs):
    if created and not instance.user:
        #Generer un nom d'utilisateur unique
        base_username = f"{instance.first_name.lower()}.{instance.last_name.lower()}"
        username = base_username
        counter = 1

        #verifier si le username existe
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}" 
            counter += 1

        #generer un mot de passe 
        password = f"{instance.first_name.upper()}@upl"

        #cree l'utilisateur
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=instance.first_name, 
            last_name=instance.last_name,
            email=instance.email
        )

        #associer l'utilisateur au fonctionnaire
        instance.user = user
        instance.save()

        #cree le profile lie a l'utilisateur
        Profiles.objects.create(user=user, staff=instance)
        
        #envoyer les coordonnees de connexion par email
        send_login_credentials_email(user, instance, password)
