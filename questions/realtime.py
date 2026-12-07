import time

import jwt
from django.conf import settings


def question_channel(question_id):
    return f'question:{question_id}'


def connection_token(user):
    return jwt.encode(
        {'sub': str(user.pk) if user.is_authenticated else '', 'exp': int(time.time()) + 900},
        settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY,
        algorithm='HS256',
    )
