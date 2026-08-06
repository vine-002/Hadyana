from django.core.management.base import BaseCommand
from recipes.models import Category

CATEGORIES = [
    ("Sadza", "The staple of every Zimbabwean table."),
    ("Vegetables (Muriwo)", "Traditional greens and vegetable relishes."),
    ("Meat (Nyama)", "Beef, chicken, goat, and game dishes."),
    ("Traditional Drinks", "Maheu, mazoe, and other Zimbabwean beverages."),
    ("Snacks & Sides", "Maputi, chimodho, and everyday snacks."),
    ("Breakfast", "Bota, tea, and morning favorites."),
    ("Desserts & Sweet Treats", "Sweet dishes for special occasions."),
]


class Command(BaseCommand):
    help = "Seeds Hadyana with default Zimbabwean food categories."

    def handle(self, *args, **options):
        created_count = 0
        for name, description in CATEGORIES:
            category, created = Category.objects.get_or_create(
                name=name, defaults={"description": description}
            )
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(
            f"Done. {created_count} new categories created, "
            f"{len(CATEGORIES) - created_count} already existed."
        ))
