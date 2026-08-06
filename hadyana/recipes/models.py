from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify
from django.utils import timezone


class Category(models.Model):
    """A traditional food category, e.g. Sadza & Mealie Meal, Muriwo, Nyama."""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('recipe_list_by_category', kwargs={'slug': self.slug})


class Recipe(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    PROVINCE_CHOICES = [
        ('harare', 'Harare'),
        ('bulawayo', 'Bulawayo'),
        ('manicaland', 'Manicaland'),
        ('mashonaland_central', 'Mashonaland Central'),
        ('mashonaland_east', 'Mashonaland East'),
        ('mashonaland_west', 'Mashonaland West'),
        ('masvingo', 'Masvingo'),
        ('matabeleland_north', 'Matabeleland North'),
        ('matabeleland_south', 'Matabeleland South'),
        ('midlands', 'Midlands'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recipes')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='recipes')
    description = models.TextField(
        help_text="A short intro - what is this dish, and where in Zimbabwe is it from?"
    )
    image = models.ImageField(upload_to='recipe_images/', blank=True, null=True)
    origin_note = models.CharField(
        max_length=255, blank=True,
        help_text="Optional: region, province, or family tradition behind this dish."
    )
    prep_time_minutes = models.PositiveIntegerField(default=10)
    cook_time_minutes = models.PositiveIntegerField(default=20)
    servings = models.PositiveIntegerField(default=4)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy')
    province = models.CharField(
        max_length=30, choices=PROVINCE_CHOICES, blank=True,
        help_text="Optional: which province this dish is most associated with."
    )
    is_vegetarian = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Recipe.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('recipe_detail', kwargs={'slug': self.slug})

    @property
    def total_time_minutes(self):
        return self.prep_time_minutes + self.cook_time_minutes


class Ingredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='ingredients')
    quantity = models.CharField(max_length=50, help_text="e.g. 2 cups, 500g, 1 tsp")
    name = models.CharField(max_length=150, help_text="e.g. mealie meal, salt, dried kapenta")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.quantity} {self.name}"


class Step(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='steps')
    order = models.PositiveIntegerField(default=0)
    instruction = models.TextField()

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"Step {self.order} - {self.recipe.title}"


class Favorite(models.Model):
    """Lets a user bookmark a recipe to find it again quickly."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'recipe')

    def __str__(self):
        return f"{self.user.username} likes {self.recipe.title}"


class Report(models.Model):
    """A flag raised by a user saying a recipe looks wrong (bad ingredients,
    unclear steps, wrong photo, etc). Gives the author a chance to fix it
    before staff step in.
    """
    REASON_INGREDIENTS = 'ingredients'
    REASON_STEPS = 'steps'
    REASON_IMAGE = 'image'
    REASON_OTHER = 'other'
    REASON_CHOICES = [
        (REASON_INGREDIENTS, 'Incorrect ingredients or quantities'),
        (REASON_STEPS, 'Incorrect or unclear steps'),
        (REASON_IMAGE, 'Wrong or misleading photo'),
        (REASON_OTHER, 'Something else'),
    ]

    STATUS_OPEN = 'open'
    STATUS_ESCALATED = 'escalated'
    STATUS_RESOLVED = 'resolved'
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open - waiting on author'),
        (STATUS_ESCALATED, 'Escalated to staff'),
        (STATUS_RESOLVED, 'Resolved'),
    ]

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='reports')
    reported_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_filed')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, default=REASON_OTHER)
    details = models.TextField(blank=True, help_text="What exactly looks wrong?")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    escalated_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='reports_resolved'
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report on {self.recipe.title} ({self.get_status_display()})"

    @property
    def is_open(self):
        return self.status in (self.STATUS_OPEN, self.STATUS_ESCALATED)

    def escalate(self):
        self.status = self.STATUS_ESCALATED
        self.escalated_at = timezone.now()
        self.save(update_fields=['status', 'escalated_at'])

    def resolve(self, user=None):
        self.status = self.STATUS_RESOLVED
        self.resolved_at = timezone.now()
        self.resolved_by = user
        self.save(update_fields=['status', 'resolved_at', 'resolved_by'])


class Notification(models.Model):
    """A lightweight in-app notification, e.g. 'your recipe was flagged'."""
    TYPE_RECIPE_FLAGGED = 'recipe_flagged'
    TYPE_RECIPE_FLAGGED_STAFF = 'recipe_flagged_staff'
    TYPE_RECIPE_ESCALATED = 'recipe_escalated'
    TYPE_REPORT_RESOLVED = 'report_resolved'
    TYPE_CHOICES = [
        (TYPE_RECIPE_FLAGGED, 'Recipe flagged'),
        (TYPE_RECIPE_FLAGGED_STAFF, 'Recipe flagged (staff FYI)'),
        (TYPE_RECIPE_ESCALATED, 'Recipe escalated to staff'),
        (TYPE_REPORT_RESOLVED, 'Report resolved'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True
    )
    report = models.ForeignKey(
        Report, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"To {self.recipient.username}: {self.message}"
