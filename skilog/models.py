"""
Database design for Ski Resort Explorer.

Tables (Django adds an auto-increment `id` primary key to each):
  skilog_mountainrange     (id PK, name UNIQUE)
  skilog_metroarea         (id PK, name, state)                         UNIQUE(name, state)
  skilog_skipass           (id PK, name UNIQUE)
  skilog_resort            (id PK, name UNIQUE, city, state,
                            mountain_range_id FK->mountainrange,
                            nearest_metro_id  FK->metroarea, miles_to_nearest_metro,
                            base_elev_ft, summit_elev_ft, skiable_acres, num_lifts)
  skilog_resort_passes     (id PK, resort_id FK->resort, skipass_id FK->skipass)   many-to-many
  skilog_seasonsnowfall    (id PK, resort_id FK->resort, season, total_snowfall_in) UNIQUE(resort, season)
  skilog_monthlyclimate    (id PK, resort_id FK->resort, month 1-12, avg_high_f, avg_low_f) UNIQUE(resort, month)
  skilog_snowcondition     (id PK, name UNIQUE)
  skilog_friend            (id PK, name UNIQUE)
  skilog_skiday            (id PK, date, resort_id FK->resort, condition_id FK->snowcondition,
                            runs, vertical_skied_ft, rating, notes)              MAIN TABLE
  skilog_skiday_companions (id PK, skiday_id FK->skiday, friend_id FK->friend)  many-to-many
"""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class MountainRange(models.Model):
    name = models.CharField(max_length=60, unique=True)  # Wasatch Range, Sierra Nevada, ...

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class MetroArea(models.Model):
    name = models.CharField(max_length=60)   # Denver, Salt Lake City, ...
    state = models.CharField(max_length=2)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["name", "state"], name="unique_metro_name_state")]

    def __str__(self):
        return f"{self.name}, {self.state}"


class SkiPass(models.Model):
    name = models.CharField(max_length=50, unique=True)  # Epic, Ikon, ...

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Resort(models.Model):
    """One row of facts per ski area."""
    name = models.CharField(max_length=100, unique=True)
    city = models.CharField(max_length=60)
    state = models.CharField(max_length=2)
    mountain_range = models.ForeignKey(MountainRange, on_delete=models.PROTECT, related_name="resorts")
    nearest_metro = models.ForeignKey(MetroArea, on_delete=models.PROTECT, related_name="resorts",
                                      help_text="Nearest major metro area")
    miles_to_nearest_metro = models.PositiveIntegerField()
    base_elev_ft = models.PositiveIntegerField()
    summit_elev_ft = models.PositiveIntegerField()
    skiable_acres = models.PositiveIntegerField()
    num_lifts = models.PositiveIntegerField()
    passes = models.ManyToManyField(SkiPass, blank=True, related_name="resorts")

    class Meta:
        ordering = ["name"]

    @property
    def vertical_ft(self):
        return self.summit_elev_ft - self.base_elev_ft

    def __str__(self):
        return f"{self.name} ({self.state})"


class SeasonSnowfall(models.Model):
    """Total snowfall for one resort in one season. One resort -> many seasons."""
    resort = models.ForeignKey(Resort, on_delete=models.CASCADE, related_name="snowfall_seasons")
    season = models.CharField(max_length=7)  # e.g. "2024-25"
    total_snowfall_in = models.PositiveIntegerField()

    class Meta:
        ordering = ["resort", "season"]
        constraints = [models.UniqueConstraint(fields=["resort", "season"], name="unique_resort_season")]

    def __str__(self):
        return f"{self.resort.name} {self.season}: {self.total_snowfall_in} in"


class MonthlyClimate(models.Model):
    """Average temperatures for one resort in one calendar month. One resort -> 12 rows."""
    resort = models.ForeignKey(Resort, on_delete=models.CASCADE, related_name="monthly_climate")
    month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    avg_high_f = models.SmallIntegerField()
    avg_low_f = models.SmallIntegerField()

    class Meta:
        ordering = ["resort", "month"]
        constraints = [models.UniqueConstraint(fields=["resort", "month"], name="unique_resort_month")]

    def __str__(self):
        return f"{self.resort.name} month {self.month}"


class SnowCondition(models.Model):
    name = models.CharField(max_length=30, unique=True)  # Powder, Groomed, Icy, ...

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Friend(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class SkiDay(models.Model):
    """Main table: one row per (planned) day of skiing."""
    date = models.DateField()
    resort = models.ForeignKey(Resort, on_delete=models.PROTECT, related_name="ski_days")
    condition = models.ForeignKey(SnowCondition, on_delete=models.PROTECT, related_name="ski_days")
    runs = models.PositiveIntegerField()
    vertical_skied_ft = models.PositiveIntegerField()
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], help_text="1 to 5 stars"
    )
    notes = models.TextField(blank=True)
    companions = models.ManyToManyField(Friend, blank=True, related_name="ski_days")

    class Meta:
        ordering = ["-date"]
        indexes = [
            models.Index(fields=["date"]),             # report date-range filter, list ordering
            models.Index(fields=["resort", "date"]),   # report filtered by resort + date range
        ]

    def __str__(self):
        return f"{self.date} at {self.resort.name}"