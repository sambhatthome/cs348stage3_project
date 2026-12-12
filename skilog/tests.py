
from datetime import date
 
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
 
from .models import Friend, Resort, SkiDay, SnowCondition
 
 
class SkiLogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", days=20, stdout=open("/dev/null", "w"))
 
    def test_create_update_delete(self):
        resort, cond = Resort.objects.get(name="Alta"), SnowCondition.objects.get(name="Powder")
        f1, f2 = Friend.objects.all()[:2]
        data = dict(date="2026-01-15", resort=resort.pk, condition=cond.pk, runs=12,
                    vertical_skied_ft=15000, rating=5, companions=[f1.pk, f2.pk], notes="")
        r = self.client.post(reverse("skiday_create"), data)
        self.assertEqual(r.status_code, 302)
        day = SkiDay.objects.get(date=date(2026, 1, 15), resort=resort)
        self.assertEqual(day.companions.count(), 2)
 
        data.update(runs=20, companions=[f1.pk])
        self.client.post(reverse("skiday_update", args=[day.pk]), data)
        day.refresh_from_db()
        self.assertEqual((day.runs, day.companions.count()), (20, 1))
 
        self.client.post(reverse("skiday_delete", args=[day.pk]))
        self.assertFalse(SkiDay.objects.filter(pk=day.pk).exists())
 
    def test_report_filters_and_stats(self):
        alta = Resort.objects.get(name="Alta")
        SkiDay.objects.create(date=date(2030, 1, 1), resort=alta,
                              condition=SnowCondition.objects.first(), runs=10,
                              vertical_skied_ft=10000, rating=4)
        r = self.client.get(reverse("report"), {"start_date": "2030-01-01", "resort": alta.pk,
                                                "mountain_range": alta.mountain_range.pk,
                                                "nearest_metro": alta.nearest_metro.pk})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["stats"]["num_days"], 1)
        self.assertEqual(r.context["stats"]["total_vertical"], 10000)
        # Dropdowns built from DB
        self.assertContains(r, "Jackson Hole")
        self.assertContains(r, "Teton Range")
        self.assertContains(r, "Reno, NV")
 
    def test_pages_load(self):
        for name in ("skiday_list", "skiday_create", "report", "resort_list"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        r = self.client.get(reverse("report"), {"start_date": "2026-01-01", "end_date": "2025-01-01"})
        self.assertContains(r, "Start date must be on or before end date")
 
    def test_resort_facts(self):
        alta = Resort.objects.get(name="Alta")
        self.assertEqual(alta.nearest_metro.name, "Salt Lake City")
        self.assertEqual(alta.monthly_climate.count(), 12)
        self.assertEqual(alta.snowfall_seasons.count(), 4)
        r = self.client.get(reverse("resort_detail", args=[alta.pk]))
        self.assertContains(r, "Wasatch Range")
        self.assertContains(r, "2024-25")
        self.assertEqual(alta.snowfall_seasons.get(season="2022-23").total_snowfall_in, 743)
