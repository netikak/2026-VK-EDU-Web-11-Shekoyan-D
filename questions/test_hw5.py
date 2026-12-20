from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.context_processors import sidebar
from core.tasks import refresh_best_members, refresh_popular_tags

from .models import Answer, AnswerLike, Question, QuestionLike, Tag
from .tasks import email_question_author


class HomeworkFiveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.author = user_model.objects.create_user('author', email='author@example.test')
        cls.reader = user_model.objects.create_user('reader')
        cls.question = Question.objects.create(
            author=cls.author, title='Книги о природе', text='Где увидеть дельфинов?',
        )

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_search_matches_title_and_body_by_word_form(self):
        url = reverse('ajax:search')
        for query in ('книга', 'дельфин'):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(url, {'q': query}).json()['results'], [{
                    'title': self.question.title, 'url': self.question.get_absolute_url(),
                }])
        self.assertEqual(self.client.get(url, {'q': 'дель'}).json()['results'], [])

    def test_sidebar_excludes_old_content_and_reuses_cached_values(self):
        old = Question.objects.create(
            author=self.reader, title='Старый вопрос', text='Текст',
            created_at=timezone.now() - timedelta(days=120),
        )
        old.tags.create(name='old')
        current = self.question.tags.create(name='recent')
        QuestionLike.objects.create(question=old, user=self.author, value=1)
        QuestionLike.objects.create(question=self.question, user=self.reader, value=1)
        answer = Answer.objects.create(question=self.question, author=self.reader, text='В море')
        AnswerLike.objects.create(answer=answer, user=self.author, value=1)

        result = sidebar(None)
        self.assertEqual(result['popular_tags'], [current])
        self.assertEqual([member['id'] for member in result['best_members']], [self.author.pk, self.reader.pk])
        self.question.tags.clear()
        QuestionLike.objects.filter(question=self.question).delete()
        with self.assertNumQueries(0):
            self.assertEqual(sidebar(None), result)

        refresh_popular_tags()
        refresh_best_members()
        self.assertEqual(sidebar(None)['popular_tags'], [])
        self.assertEqual([member['id'] for member in sidebar(None)['best_members']], [self.reader.pk])

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_answer_enqueues_both_tasks_and_email_goes_to_question_author(self):
        self.client.force_login(self.reader)
        with (
            patch('questions.forms.publish_new_answer.delay') as publish,
            patch('questions.forms.email_question_author.delay') as email,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.client.post(self.question.get_absolute_url(), {'text': 'В океане'})
        answer = self.question.answers.get()
        publish.assert_called_once_with(self.question.pk, answer.pk)
        email.assert_called_once_with(answer.pk)

        email_question_author(answer.pk)
        self.assertEqual(mail.outbox[0].to, [self.author.email])
        self.assertIn(answer.get_absolute_url(), mail.outbox[0].body)

    def test_fragment_respects_current_viewer_and_question(self):
        answer = Answer.objects.create(question=self.question, author=self.reader, text='<b>Ответ</b>')
        url = reverse('ajax:live_answer', args=[self.question.pk, answer.pk])
        fragment = self.client.get(url).json()
        self.assertEqual(fragment['count'], 1)
        self.assertNotIn('data-correct-url', fragment['answer'])
        self.assertIn('&lt;b&gt;Ответ&lt;/b&gt;', fragment['answer'])

        self.client.force_login(self.author)
        self.assertIn('data-correct-url', self.client.get(url).json()['answer'])
        wrong_question = reverse('ajax:live_answer', args=[self.question.pk + 1, answer.pk])
        self.assertEqual(self.client.get(wrong_question).status_code, 404)
