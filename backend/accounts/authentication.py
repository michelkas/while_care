from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed
from django.conf import settings


class CookieJWTAuthentication(JWTAuthentication):
    """
    Authentification JWT via cookie plutôt que via l'en-tête Authorization.
    """
    def authenticate(self, request):
        # Déléguer d'abord à l'implémentation parent (gère le header Authorization)
        parent_result = super().authenticate(request)
        if parent_result is not None:
            return parent_result

        # Ensuite, tenter de récupérer le token depuis le cookie configuré
        cookie_name = settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token')
        raw_token = request.COOKIES.get(cookie_name)
        if not raw_token:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
            user = self.get_user(validated_token)
            return (user, validated_token)
        except (InvalidToken, AuthenticationFailed):
            return None