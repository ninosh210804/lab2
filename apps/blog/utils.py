from django.utils.text import slugify

from apps.blog.models import Post

DEFAULT_SLUG = "post"


def unique_slug(base: str, used: set[str]) -> str:
    """``my-post``, ``my-post-2``, ``my-post-3``... Adds the result to ``used``."""
    slug = base or DEFAULT_SLUG
    candidate = slug
    number = 2
    while candidate in used:
        candidate = f"{slug}-{number}"
        number += 1
    used.add(candidate)
    return candidate


def unique_post_slug(title: str) -> str:
    """A slug made from the title that no post has yet (same rule as ``seed``)."""
    base = slugify(title) or DEFAULT_SLUG
    # Only the slugs that can clash: ``base`` and ``base-2``, ``base-3``...
    used = set(Post.objects.filter(slug__startswith=base).values_list("slug", flat=True))
    return unique_slug(base, used)
