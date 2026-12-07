from smtplib import SMTPException

import requests
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Answer
from .realtime import question_channel


@shared_task(autoretry_for=(requests.RequestException,), retry_backoff=True)
def publish_new_answer(question_id, answer_id):
    if not settings.CENTRIFUGO_HTTP_API_KEY:
        return
    response = requests.post(
        settings.CENTRIFUGO_API_URL,
        headers={'X-API-Key': settings.CENTRIFUGO_HTTP_API_KEY},
        json={'channel': question_channel(question_id), 'data': {'answer_id': str(answer_id)}},
        timeout=5,
    )
    response.raise_for_status()
    if error := response.json().get('error'):
        raise RuntimeError(f'Centrifugo publish failed: {error}')


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=True)
def email_question_author(answer_id):
    answer = Answer.objects.select_related('question__author', 'author').filter(pk=answer_id).first()
    if answer is None or not answer.question.author.email:
        return

    url = f'{settings.SITE_URL}{answer.get_absolute_url()}'
    send_mail(
        'Новый ответ на ваш вопрос',
        f'Пользователь {answer.author.username} ответил на вопрос «{answer.question.title}».\n\n'
        f'{answer.text}\n\n{url}',
        settings.DEFAULT_FROM_EMAIL,
        [answer.question.author.email],
    )
