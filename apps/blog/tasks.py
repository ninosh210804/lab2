from celery import shared_task
from django.core.mail import send_mail

from apps.blog.models import Comment

UNKNOWN_AUTHOR_NAME = "Someone"


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Email the author of a post about a new comment.

    Gets the id, not the comment: task arguments go to Redis as JSON.
    """
    comment = (
        Comment.objects.select_related("author", "post__author").filter(pk=comment_id).first()
    )
    if comment is None:  # deleted before the worker took the task
        return
    post = comment.post
    if comment.author_id == post.author_id:  # a comment on your own post
        return

    # A newline in the subject makes send_mail() fail.
    title = " ".join(post.title.split())
    send_mail(
        subject=f'New comment on "{title}"',
        message=f"{comment.author.get_full_name() or UNKNOWN_AUTHOR_NAME} wrote:\n\n{comment.body}",
        from_email=None,  # DEFAULT_FROM_EMAIL
        recipient_list=[post.author.email],
    )
