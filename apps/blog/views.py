from typing import Any

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.status import HTTP_201_CREATED, HTTP_204_NO_CONTENT

from apps.blog.constants import CATEGORIES_CACHE_KEY, TAGS_CACHE_KEY
from apps.blog.mixins import CachedListMixin, PostLookupMixin, ValidSerializerMixin
from apps.blog.models import Category, Post, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsPostAuthor, IsPostAuthorOrStaff
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email


class CategoryViewSet(CachedListMixin, viewsets.ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        data = self.get_cached_list(
            CATEGORIES_CACHE_KEY, Category.objects.order_by("name"), CategorySerializer
        )
        return Response(data)


class TagViewSet(CachedListMixin, viewsets.ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        data = self.get_cached_list(TAGS_CACHE_KEY, Tag.objects.order_by("name"), TagSerializer)
        return Response(data)


class PostViewSet(ValidSerializerMixin, PostLookupMixin, viewsets.ViewSet):
    # An action that is not here is closed (the default is IsAuthenticated).
    action_permissions: dict[str, list[type[BasePermission]]] = {
        "list": [AllowAny],
        "retrieve": [AllowAny],
        "create": [IsAuthenticated],
        "partial_update": [IsAuthenticated, IsPostAuthor],
        "destroy": [IsAuthenticated, IsPostAuthorOrStaff],
    }

    def get_permissions(self) -> list[BasePermission]:
        classes = self.action_permissions.get(self.action, self.permission_classes)
        return [permission() for permission in classes]

    def list(self, request: Request) -> Response:
        queryset = self.published_posts()
        category_slug = request.query_params.get("category")
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        # A plain ViewSet does not paginate by itself.
        paginator = PostPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(PostListSerializer(page, many=True).data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(PostDetailSerializer(self.get_post(pk)).data)

    def create(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(PostWriteSerializer, request.data)
        post = serializer.save(author=request.user)
        return Response(self.post_data(post), status=HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post(pk)
        serializer = self.get_valid_serializer(
            PostWriteSerializer, request.data, instance=post, partial=True
        )
        serializer.save()
        return Response(self.post_data(post))

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        self.get_post(pk).delete()
        return Response(status=HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="comments",
        permission_classes=[IsAuthenticatedOrReadOnly],
    )
    def comments(self, request: Request, pk: str | None = None) -> Response:
        # Only published posts have comments: a draft is 404 for everyone.
        post = self.get_post(pk, Post.objects.filter(status=Post.Status.PUBLISHED))
        if request.method == "POST":
            serializer = self.get_valid_serializer(CommentSerializer, request.data)
            comment = serializer.save(author=request.user, post=post)
            # The id, not the object: task arguments go to Redis as JSON.
            send_new_comment_email.delay(comment.id)
            return Response(serializer.data, status=HTTP_201_CREATED)
        comments = post.comments.select_related("author").order_by("created_at", "id")
        return Response(CommentSerializer(comments, many=True).data)

    def post_data(self, post: Post) -> dict[str, Any]:
        """A post in the "one post" format. Read again: tags and counts changed."""
        return PostDetailSerializer(self.posts().get(pk=post.pk)).data
