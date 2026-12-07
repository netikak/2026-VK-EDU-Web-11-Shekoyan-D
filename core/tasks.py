from celery import shared_task

from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, best_members, popular_tags, refresh


@shared_task
def refresh_popular_tags():
    refresh(POPULAR_TAGS_KEY, popular_tags)


@shared_task
def refresh_best_members():
    refresh(BEST_MEMBERS_KEY, best_members)
