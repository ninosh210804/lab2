from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.blog.models import Post


class IsPostAuthor(BasePermission):
    """Only the author of the post."""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        return obj.author_id == request.user.id


class IsPostAuthorOrStaff(IsPostAuthor):
    """The author of the post or a staff user."""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        return request.user.is_staff or super().has_object_permission(request, view, obj)
