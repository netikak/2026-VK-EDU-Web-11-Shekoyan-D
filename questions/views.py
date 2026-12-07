from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotFound, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from core.utils import paginate
from .forms import AnswerForm, QuestionForm
from .models import ANSWERS_PER_PAGE, Answer, Question, Tag
from .realtime import connection_token, question_channel


def question_list(request, template, questions, **context):
    return render(request, template, {'page': paginate(questions, request), **context})


def index(request):
    return question_list(request, 'questions/index.html', Question.objects.new(request.user))


def hot(request):
    return question_list(request, 'questions/hot.html', Question.objects.hot(request.user))


def tag_questions(request, tag_name):
    tag = get_object_or_404(Tag, name=tag_name)
    questions = Question.objects.by_tag(tag, request.user)
    return question_list(request, 'questions/tag.html', questions, tag_name=tag.name)


def render_question(request, question, form):
    page = paginate(question.answers.for_display(request.user), request, per_page=ANSWERS_PER_PAGE)
    return render(request, 'questions/question.html', {
        'question': question, 'page': page, 'form': form,
        'realtime': bool(settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY),
        'websocket_path': settings.CENTRIFUGO_WS_PATH,
        'channel': question_channel(question.pk),
    })


@login_required
def add_answer(request, question):
    form = AnswerForm(request.POST)
    if form.is_valid():
        return redirect(form.save(question=question, author=request.user))
    return render_question(request, question, form)


@require_http_methods(['GET', 'HEAD', 'POST'])
def question_detail(request, question_id):
    question = get_object_or_404(Question.objects.for_display(request.user), pk=question_id)
    if request.method == 'POST':
        return add_answer(request, question)
    return render_question(request, question, AnswerForm())


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def ask(request):
    form = QuestionForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        return redirect(form.save(author=request.user))
    return render(request, 'questions/ask.html', {'form': form})


@require_safe
def search_suggestions(request):
    text = request.GET.get('q', '').strip()
    questions = Question.objects.search(text[:150]).only('title')[:8] if len(text) >= 2 else ()
    return JsonResponse({
        'results': [{'title': item.title, 'url': item.get_absolute_url()} for item in questions],
    })


@require_safe
@never_cache
def realtime_token(request):
    if not settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY:
        return HttpResponseNotFound()
    return JsonResponse({'token': connection_token(request.user)})


@require_safe
@never_cache
def live_answer(request, question_id, answer_id):
    answer = get_object_or_404(
        Answer.objects.for_display(request.user).select_related('question'),
        pk=answer_id, question_id=question_id,
    )
    page = paginate(answer.question.answers.all(), request, per_page=ANSWERS_PER_PAGE)
    return JsonResponse({
        'answer': render_to_string(
            'questions/includes/answer_card.html',
            {'answer': answer, 'question': answer.question, 'user': request.user},
        ),
        'count': page.paginator.count,
        'pagination': render_to_string(
            'core/includes/pagination.html', {'page': page, 'aria_label': 'Страницы ответов'},
        ),
    })
