# accounts/middleware.py
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from datetime import datetime, timedelta
from .utils import set_current_user


class JWTRefreshMiddleware(MiddlewareMixin):
    """
    Middleware léger qui rafraîchit le cookie `access_token` si le `refresh_token`
    est présent et que l'access_token est proche de son expiration.

    NOTE: on évite d'appeler directement des vues ici; on utilise la logique
    minimale pour générer un nouveau access token depuis le refresh token.
    """

    def process_request(self, request):
        """Définit l'utilisateur courant si accessible.

        Ce hook est appelé avant que l'AuthenticationMiddleware ne définisse
        `request.user`, donc il sert surtout de fallback dans les cas où le
        middleware d'authentification a déjà exécuté (e.g. dans certains tests).
        Nous utilisons **également** process_view pour garantir la présence du
        user avant l'exécution de la vue.
        """
        if hasattr(request, 'user') and request.user and request.user.is_authenticated:
            set_current_user(request.user)
        return None

    def process_view(self, request, view_func, view_args, view_kwargs):
        """Exécuté après AuthenticationMiddleware mais avant la vue.

        C'est ici que l'on enregistre l'utilisateur connecté pour les sauvegardes
        de modèles qui se produisent dans la vue.
        """
        if hasattr(request, 'user') and request.user and request.user.is_authenticated:
            set_current_user(request.user)
        return None

    def process_response(self, request, response):
        # Ne s'applique qu'aux réponses JSON ou DRF (Response ayant .data)
        content_type = response.get('Content-Type', '')
        if not hasattr(response, 'data') and 'application/json' not in content_type:
            return response

        access_token = request.COOKIES.get(settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'))
        refresh_token = request.COOKIES.get(settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token'))

        if not access_token or not refresh_token:
            return response

        try:
            decoded = AccessToken(access_token, verify=False)
            exp_timestamp = int(decoded['exp'])
            exp_datetime = datetime.utcfromtimestamp(exp_timestamp)

            if exp_datetime - datetime.utcnow() < timedelta(minutes=5):
                # Rafraîchir manuellement en instanciant RefreshToken
                from rest_framework_simplejwt.tokens import RefreshToken

                try:
                    refresh = RefreshToken(refresh_token)
                    new_access = str(refresh.access_token)

                    response.set_cookie(
                        key=settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'),
                        value=new_access,
                        max_age=24 * 60 * 60,
                        httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                        samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                        secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                        path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
                    )
                except Exception:
                    # Si refresh invalide, ne pas interrompre la réponse
                    pass

        except (TokenError, KeyError, Exception):
            pass

        # vider le contexte pour éviter les fuites entre requêtes
        set_current_user(None)
        return response