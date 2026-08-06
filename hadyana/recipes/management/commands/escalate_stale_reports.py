from django.core.management.base import BaseCommand

from recipes.notifications import REPORT_ESCALATION_DAYS, escalate_stale_reports


class Command(BaseCommand):
    help = (
        "Escalate recipe reports that have sat open longer than "
        "HADYANA_REPORT_ESCALATION_DAYS (default 3 days) and notify staff. "
        "Run this on a schedule, e.g. a daily cron job / Heroku Scheduler task:\n"
        "    python manage.py escalate_stale_reports"
    )

    def handle(self, *args, **options):
        escalated = escalate_stale_reports()
        if not escalated:
            self.stdout.write(self.style.SUCCESS(
                f"No reports older than {REPORT_ESCALATION_DAYS} day(s) waiting on an author."
            ))
            return
        self.stdout.write(self.style.WARNING(f"Escalated {len(escalated)} report(s) to staff:"))
        for report in escalated:
            self.stdout.write(f"  - #{report.id}: {report.recipe.title!r} (reported by {report.reported_by.username})")
