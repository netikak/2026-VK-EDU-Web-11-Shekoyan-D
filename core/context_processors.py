from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, best_members, cached, popular_tags


def sidebar(request):
    return {
        'popular_tags': cached(POPULAR_TAGS_KEY, popular_tags),
        'best_members': cached(BEST_MEMBERS_KEY, best_members),
    }
