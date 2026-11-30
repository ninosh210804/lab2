from typing import Any

from django.core.cache import cache
from django.db.models import Count, Model, Q, QuerySet
from rest_framework.generics import get_object_or_404
from rest_framework.serializers import BaseSerializer

from apps.blog.constants import CACHE_TIMEOUT
from apps.blog.models import Post


class ValidSerializerMixin:
    """Check the data once: wrong data answers ``400`` with the serializer's errors."""

    def get_valid_serializer(
        self, serializer_class: type[BaseSerializer], data: Any, **kwargs: Any
    ) -> BaseSerializer:
        serializer = serializer_class(data=data, **kwargs)
        serializer.is_valid(raise_exception=True)
        return serializer


class PostLookupMixin:
    """Find a post or answer ``404``. Works with a plain ``ViewSet``."""

    def posts(self) -> QuerySet[Post]:
        """Posts with everything the serializers need, in a fixed order (no N+1)."""
        return (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments"))
            .order_by("-created_at", "-id")
        )

    def published_posts(self) -> QuerySet[Post]:
        return self.posts().filter(status=Post.Status.PUBLISHED)

    def visible_posts(self) -> QuerySet[Post]:
        """Published posts + the drafts of the current user."""
        user = self.request.user
        if not user.is_authenticated:
            return self.published_posts()
        return self.posts().filter(Q(status=Post.Status.PUBLISHED) | Q(author=user))

    def get_post(self, pk: str, queryset: QuerySet[Post] | None = None) -> Post:
        """The post with this id, or ``404``. A bad id (``abc``) is ``404`` too.

        A plain ``ViewSet`` does not check object permissions by itself, so they
        are checked here. Only the permission classes of the current action are
        used: a comment action has no object permissions, so any logged-in user
        may comment.
        """
        if queryset is None:
            queryset = self.visible_posts()
        post = get_object_or_404(queryset, pk=pk)
        self.check_object_permissions(self.request, post)
        return post


class CachedListMixin:
    """Answer a list from the cache. On a miss, read the database and fill the cache."""

    def get_cached_list(
        self, key: str, queryset: QuerySet[Model], serializer_class: type[BaseSerializer]
    ) -> list[dict[str, Any]]:
        data = cache.get(key)
        if data is None:
            data = list(serializer_class(queryset, many=True).data)
            cache.set(key, data, CACHE_TIMEOUT)
        return data
