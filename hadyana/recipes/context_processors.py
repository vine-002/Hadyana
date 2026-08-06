def notifications(request):
    """Adds `unread_notifications_count` to every template context so the
    navbar bell can show a badge without every view needing to pass it."""
    if request.user.is_authenticated:
        count = request.user.notifications.filter(is_read=False).count()
    else:
        count = 0
    return {'unread_notifications_count': count}
