from rest_framework.pagination import PageNumberPagination

from apps.blog.constants import POSTS_PAGE_SIZE


class PostPagination(PageNumberPagination):
    page_size = POSTS_PAGE_SIZE
