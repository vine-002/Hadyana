"""
Shared logic for the recipe-flagging / notification workflow, used by both
the website views (views.py) and the mobile API (api_views.py) so the two
never drift apart.

Flow:
1. A member spots a mistake and files a Report on a recipe.
2. Both the recipe's author AND every staff user are notified right away.
   - The author's notification asks them to fix it, with a deadline
     (HADYANA_REPORT_ESCALATION_DAYS, default 3).
   - Staff get an FYI notification at the same time, so they're aware from
     the start, but the message makes clear the author has first refusal to
     fix it themselves before the deadline.
3. If nobody resolves the report before the deadline, escalate_stale_reports()
   (run periodically, see recipes/management/commands/escalate_stale_reports.py)
   flips it to "escalated" and sends staff a follow-up notification saying
   the grace period has passed, so they can edit or remove the recipe from
   the moderation queue.
4. Whoever resolves the report (author fixing it, or staff moderating) marks
   it resolved, which notifies the original reporter.
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Notification, Report

REPORT_ESCALATION_DAYS = getattr(settings, 'HADYANA_REPORT_ESCALATION_DAYS', 3)


def _grace_period_text():
    return f'{REPORT_ESCALATION_DAYS} day{"s" if REPORT_ESCALATION_DAYS != 1 else ""}'


def create_report(recipe, reported_by, reason, details=''):
    """File a new report on a recipe and notify its author *and* staff right away.
    The author gets a grace period to fix it themselves before staff are expected
    to step in - staff just get an early heads-up, not a call to action yet."""
    report = Report.objects.create(
        recipe=recipe,
        reported_by=reported_by,
        reason=reason,
        details=details,
    )
    reason_label = report.get_reason_display().lower()

    Notification.objects.create(
        recipient=recipe.author,
        notification_type=Notification.TYPE_RECIPE_FLAGGED,
        recipe=recipe,
        report=report,
        message=(
            f'A member flagged "{recipe.title}" for {reason_label}. '
            f'Please review and fix it within {_grace_period_text()}, or staff will step in.'
        ),
    )

    for staff in User.objects.filter(is_staff=True):
        Notification.objects.create(
            recipient=staff,
            notification_type=Notification.TYPE_RECIPE_FLAGGED_STAFF,
            recipe=recipe,
            report=report,
            message=(
                f'Heads up: "{recipe.title}" was flagged for {reason_label}. '
                f'{recipe.author.username} has been notified and has {_grace_period_text()} '
                f'to fix it before this needs staff attention.'
            ),
        )

    return report


def user_can_report(recipe, user):
    """A user can report a recipe if they're logged in, didn't write it,
    and don't already have an open report on it."""
    if not user.is_authenticated:
        return False
    if recipe.author_id == user.id:
        return False
    return not Report.objects.filter(
        recipe=recipe, reported_by=user, status__in=[Report.STATUS_OPEN, Report.STATUS_ESCALATED]
    ).exists()


def escalate_stale_reports(now=None):
    """Escalate any open report older than the escalation window and notify staff.
    Intended to be run on a schedule (see the escalate_stale_reports management command)."""
    now = now or timezone.now()
    cutoff = now - timezone.timedelta(days=REPORT_ESCALATION_DAYS)
    stale_reports = Report.objects.filter(status=Report.STATUS_OPEN, created_at__lte=cutoff)
    staff_users = list(User.objects.filter(is_staff=True))

    escalated = []
    for report in stale_reports:
        report.escalate()
        for staff in staff_users:
            Notification.objects.create(
                recipient=staff,
                notification_type=Notification.TYPE_RECIPE_ESCALATED,
                recipe=report.recipe,
                report=report,
                message=(
                    f'"{report.recipe.title}" was flagged {REPORT_ESCALATION_DAYS}+ days ago '
                    f'and hasn\'t been fixed. Please review it in the moderation queue.'
                ),
            )
        escalated.append(report)
    return escalated


def resolve_report(report, resolved_by, note=''):
    """Mark a report resolved and let the original reporter know."""
    report.resolve(user=resolved_by)
    Notification.objects.create(
        recipient=report.reported_by,
        notification_type=Notification.TYPE_REPORT_RESOLVED,
        recipe=report.recipe,
        report=report,
        message=f'Thanks for the heads up — your report on "{report.recipe.title}" has been resolved.'
        + (f' {note}' if note else ''),
    )
    return report
