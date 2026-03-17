
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.conf import settings
from typing import Any, Dict, cast

User = get_user_model()
from .serializers import UserSerializer, UserCreateSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Login avec formulaire personnalisé qui set les cookies
    """
    def post(self, request, *args, **kwargs):
        response: Response = super().post(request, *args, **kwargs)
        
        if response.status_code == 200:
            # Utiliser les tokens renvoyés par la vue parent
            response_data: Dict[str, Any] = cast(Dict[str, Any], response.data)
            access_token = response_data.get('access')
            refresh_token = response_data.get('refresh')

            # Récupérer l'utilisateur et ajouter ses données
            request_data: Dict[str, Any] = cast(Dict[str, Any], request.data)
            username = request_data.get('username')
            try:
                user = User.objects.get(username=username)
                response_data['user'] = UserSerializer(user).data
                user.last_login = timezone.now()
                user.save()
            except User.DoesNotExist:
                pass

            # Configurer les cookies si tokens présents
            cookie_name_access = settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token')
            cookie_name_refresh = settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token')
            if access_token:
                response.set_cookie(
                    key=cookie_name_access,
                    value=access_token,
                    max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_ACCESS_MAX_AGE', 24 * 60 * 60),
                    httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                    samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                    secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                    path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
                )

            if refresh_token:
                response.set_cookie(
                    key=cookie_name_refresh,
                    value=refresh_token,
                    max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH_MAX_AGE', 7 * 24 * 60 * 60),
                    httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                    samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                    secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                    path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
                )
        
        return response

class LoginView(APIView):
    """
    Vue de login avec formulaire personnalisé (alternative)
    """
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'error': 'Username et password requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(username=username)
            if user.check_password(password):
                # Générer les tokens
                refresh = RefreshToken.for_user(user)
                
                response = Response({
                    'user': {
                        'id': user.pk,
                        'username': user.username,
                        'email': user.email,
                    },
                    'message': 'Login réussi'
                })
                
                # Set cookies en respectant la configuration
                cookie_name_access = settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token')
                cookie_name_refresh = settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token')

                response.set_cookie(
                    key=cookie_name_access,
                    value=str(refresh.access_token),
                    max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_ACCESS_MAX_AGE', 24 * 60 * 60),
                    httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                    samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                    secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                    path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
                )

                response.set_cookie(
                    key=cookie_name_refresh,
                    value=str(refresh),
                    max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH_MAX_AGE', 7 * 24 * 60 * 60),
                    httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                    samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                    secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                    path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
                )
                
                return response
            else:
                return Response(
                    {'error': 'Identifiants invalides'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        except User.DoesNotExist:
            return Response(
                {'error': 'Utilisateur non trouvé'},
                status=status.HTTP_401_UNAUTHORIZED
            )

class LogoutView(APIView):
    """
    Logout qui supprime les cookies
    """
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        try:
            # Blacklister le refresh token si présent
            refresh_token = request.data.get('refresh_token') or \
                           request.COOKIES.get('refresh_token')
            
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            
            # Réponse qui supprime les cookies
            response = Response(
                {'message': 'Déconnexion réussie'},
                status=status.HTTP_200_OK
            )
            
            response.delete_cookie(settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'))
            response.delete_cookie(settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token'))
            
            return response
            
        except Exception as e:
            response = Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
            response.delete_cookie(settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'))
            response.delete_cookie(settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token'))
            return response

class RefreshTokenView(APIView):
    """
    Rafraîchir le token via cookie
    """
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        refresh_token = request.data.get('refresh') or \
                       request.COOKIES.get('refresh_token')
        
        if not refresh_token:
            return Response(
                {'error': 'Refresh token manquant'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            token = RefreshToken(refresh_token)
            new_access = str(token.access_token)

            response = Response({'access': new_access})

            # Mettre à jour le cookie access_token
            response.set_cookie(
                key=settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'),
                value=new_access,
                max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_ACCESS_MAX_AGE', 24 * 60 * 60),
                httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
                samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
                secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
                path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
            )

            return response

        except Exception:
            return Response({'error': 'Token invalide'}, status=status.HTTP_401_UNAUTHORIZED)

class CheckAuthView(APIView):
    """
    Vérifier si l'utilisateur est authentifié
    """
    permission_classes = (permissions.AllowAny,)
    
    def get(self, request):
        # Vérifier via cookies
        access_token = request.COOKIES.get(settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token'))
        
        if access_token:
            try:
                from rest_framework_simplejwt.tokens import AccessToken
                token = AccessToken(access_token)
                user_id = token['user_id']
                user = User.objects.get(id=user_id)
                
                return Response({
                    'authenticated': True,
                    'user': {
                        'id': user.pk,
                        'username': user.username,
                        'email': user.email,
                    }
                })
            except Exception:
                pass
        
        return Response({
            'authenticated': False,
            'user': None
        })


class RegisterView(generics.CreateAPIView):
    """Créer un utilisateur et retourner les tokens via cookies."""
    serializer_class = UserCreateSerializer
    permission_classes = (permissions.AllowAny,)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Générer tokens et set cookies
        refresh = RefreshToken.for_user(user)
        response = Response({'user': UserSerializer(user).data}, status=status.HTTP_201_CREATED)

        cookie_name_access = settings.SIMPLE_JWT.get('AUTH_COOKIE', 'access_token')
        cookie_name_refresh = settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH', 'refresh_token')

        response.set_cookie(
            key=cookie_name_access,
            value=str(refresh.access_token),
            max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_ACCESS_MAX_AGE', 24 * 60 * 60),
            httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
            samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
            secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
            path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
        )

        response.set_cookie(
            key=cookie_name_refresh,
            value=str(refresh),
            max_age=settings.SIMPLE_JWT.get('AUTH_COOKIE_REFRESH_MAX_AGE', 7 * 24 * 60 * 60),
            httponly=settings.SIMPLE_JWT.get('AUTH_COOKIE_HTTP_ONLY', True),
            samesite=settings.SIMPLE_JWT.get('AUTH_COOKIE_SAMESITE', 'Lax'),
            secure=settings.SIMPLE_JWT.get('AUTH_COOKIE_SECURE', False),
            path=settings.SIMPLE_JWT.get('AUTH_COOKIE_PATH', '/')
        )

        return response


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Récupérer / mettre à jour le profil de l'utilisateur authentifié."""
    serializer_class = UserSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        return self.request.user