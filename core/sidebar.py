from datetime import timedelta

from django.core.cache import cache
from django.db.models import Max
from django.utils import timezone
from django_redis.exceptions import ConnectionInterrupted
from redis.exceptions import ConnectionError, TimeoutError

from questions.models import Answer, Question, Tag


POPULAR_TAGS_KEY = 'sidebar:popular-tags:v1'
BEST_MEMBERS_KEY = 'sidebar:best-members:v1'
CACHE_ERRORS = (ConnectionInterrupted, ConnectionError, TimeoutError)


def popular_tags():
    return list(Tag.objects.popular()[:10])


def best_members():
    since = timezone.now() - timedelta(days=7)
    candidates = {}
    for model in (Question, Answer):
        results = (
            model.objects.filter(created_at__gte=since).with_rating()
            .values('author_id', 'author__username', 'author__first_name')
            .annotate(score=Max('rating')).filter(score__gt=0)
            .order_by('-score', 'author_id')[:10]
        )
        for row in results:
            member = {
                'id': row['author_id'],
                'username': row['author__username'],
                'first_name': row['author__first_name'],
                'score': row['score'],
            }
            previous = candidates.get(member['id'])
            if previous is None or member['score'] > previous['score']:
                candidates[member['id']] = member
    return sorted(candidates.values(), key=lambda member: (-member['score'], member['id']))[:10]


def refresh(key, calculate):
    value = calculate()
    cache.set(key, value)
    return value


def cached(key, calculate):
    try:
        return cache.get_or_set(key, calculate)
    except CACHE_ERRORS:
        return calculate()
