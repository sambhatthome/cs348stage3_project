"""Fill the database with sample data:  python manage.py seed --reset

NOTE: Resort facts (elevations, acres, lifts, distances) are approximate published figures.
Season snowfall totals are from OnTheSnow historical snowfall pages (onthesnow.com, checked Nov 2026).
Resort facts (acres, lifts, elevations) checked against OnTheSnow resort pages (Nov 2026).
Monthly temperatures are long-term averages for a nearby town/station (see TEMPS below);
Breckenridge's are still an approximate curve because no complete source was found.
Ski days are hypothetical plans for the 2027-28 season.
"""
import math
import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from skilog.models import (Friend, MetroArea, MonthlyClimate, MountainRange, Resort, SeasonSnowfall,
                           SkiDay, SkiPass, SnowCondition)

PASSES = ["Epic", "Ikon", "Mountain Collective"]
CONDITIONS = ["Powder", "Packed Powder", "Groomed", "Spring Slush", "Icy", "Crud"]
FRIENDS = ["Arjun", "Maya", "Ethan", "Priya", "Lucas", "Sofia"]
METROS = {"Denver": "CO", "Salt Lake City": "UT", "Reno": "NV"}

# name, city, state, range, metro, miles, base, summit, acres, lifts, passes,
# (Jan high, Jan low), (Jul high, Jul low)
RESORTS = [
    ("Vail", "Vail", "CO", "Gore Range", "Denver", 100, 8120, 11570, 5317, 33,
     ["Epic"], (30, 4), (77, 43)),
    ("Breckenridge", "Breckenridge", "CO", "Tenmile Range", "Denver", 80, 9600, 12998, 2908, 35,
     ["Epic"], (29, 2), (72, 38)),
    ("Park City", "Park City", "UT", "Wasatch Range", "Salt Lake City", 30, 6800, 10023, 7300, 41,
     ["Epic"], (35, 13), (82, 49)),
    ("Alta", "Alta", "UT", "Wasatch Range", "Salt Lake City", 32, 8530, 11068, 2614, 8,
     ["Ikon", "Mountain Collective"], (30, 14), (73, 48)),
    ("Snowbird", "Snowbird", "UT", "Wasatch Range", "Salt Lake City", 30, 7760, 11000, 2500, 14,
     ["Ikon", "Mountain Collective"], (31, 14), (74, 49)),
    ("Palisades Tahoe", "Olympic Valley", "CA", "Sierra Nevada", "Reno", 45, 6200, 9050, 6000, 36,
     ["Ikon"], (41, 16), (80, 44)),
    ("Mammoth Mountain", "Mammoth Lakes", "CA", "Sierra Nevada", "Reno", 165, 7953, 11053, 3500, 25,
     ["Ikon"], (40, 17), (79, 45)),
    ("Jackson Hole", "Teton Village", "WY", "Teton Range", "Salt Lake City", 275, 6311, 10450, 2500, 13,
     ["Ikon", "Mountain Collective"], (26, 3), (80, 41)),
]
# Season total snowfall in inches, from OnTheSnow (2021-22, 2022-23, 2023-24, 2024-25)
SEASONS = ["2021-22", "2022-23", "2023-24", "2024-25"]
SNOWFALL = {
    "Vail":             [231, 329, 279, 285],
    "Breckenridge":     [265, 287, 333, 290],
    "Park City":        [199, 612, 404, 279],
    "Alta":             [307, 743, 650, 469],
    "Snowbird":         [295, 629, 490, 201],
    "Palisades Tahoe":  [340, 739, 422, 337],
    "Mammoth Mountain": [222, 718, 362, 260],
    "Jackson Hole":     [304, 547, 424, 387],
}

# Average monthly (high, low) in °F, January..December
TEMPS = {
    # Vail station, NOAA 1991-2020 normals (currentresults.com)
    "Vail": [(29, 7), (33, 9), (42, 17), (49, 24), (60, 31), (71, 36),
             (77, 42), (74, 41), (67, 34), (54, 25), (38, 15), (28, 7)],
    # Park City (usclimatedata.com)
    "Park City": [(35, 9), (37, 12), (46, 19), (55, 25), (65, 32), (75, 40),
                  (83, 47), (81, 45), (73, 37), (59, 27), (44, 17), (35, 11)],
    # Alta station, NOAA 1991-2020 (extremeweatherwatch.com)
    "Alta": [(31, 15), (31, 15), (37, 20), (42, 24), (53, 33), (65, 42),
             (73, 50), (71, 49), (62, 41), (50, 31), (38, 21), (30, 14)],
    # Snowbird's own Nov-May averages (snowbird.com); Jun-Oct from the Alta station 1 mile away
    "Snowbird": [(31, 15), (31, 15), (36, 19), (42, 25), (52, 33), (65, 42),
                 (73, 50), (71, 49), (62, 41), (50, 31), (36, 20), (30, 14)],
    # Tahoe City station, NOAA monthly normals (climate-charts.com)
    "Palisades Tahoe": [(40, 21), (41, 21), (44, 24), (51, 28), (59, 34), (71, 41),
                        (79, 47), (78, 46), (71, 41), (59, 33), (49, 26), (40, 20)],
    # Mammoth Lakes (usclimatedata.com)
    "Mammoth Mountain": [(40, 15), (40, 16), (44, 20), (50, 26), (60, 33), (69, 40),
                         (78, 45), (77, 45), (69, 38), (59, 29), (47, 21), (41, 17)],
    # Teton Village, county-level long-term averages (myperfectweather.com)
    "Jackson Hole": [(27, 5), (31, 9), (40, 17), (50, 25), (61, 33), (70, 39),
                     (80, 44), (79, 42), (69, 35), (55, 26), (39, 16), (27, 6)],
}


def monthly_temp(month, jan, jul):
    """Smooth seasonal curve: coldest in January, warmest in July."""
    w = (1 - math.cos((month - 1) * math.pi / 6)) / 2   # 0 in Jan, 1 in Jul
    return round(jan + (jul - jan) * w)


class Command(BaseCommand):
    help = "Seed the database with sample resorts, climate, snowfall and 2027-28 ski days."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing data first")
        parser.add_argument("--days", type=int, default=36)

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts["reset"]:
            SkiDay.objects.all().delete()
            Resort.objects.all().delete()   # cascades to snowfall + climate rows
            for m in (SkiPass, SnowCondition, Friend, MountainRange, MetroArea):
                m.objects.all().delete()

        rng = random.Random(348)  # fixed seed -> same data every time
        passes = {n: SkiPass.objects.get_or_create(name=n)[0] for n in PASSES}
        conds = [SnowCondition.objects.get_or_create(name=n)[0] for n in CONDITIONS]
        friends = [Friend.objects.get_or_create(name=n)[0] for n in FRIENDS]
        metros = {n: MetroArea.objects.get_or_create(name=n, state=s)[0] for n, s in METROS.items()}

        resorts = []
        for (name, city, st, rng_name, metro, miles, base, summit, acres, lifts, ps,
             jan, jul) in RESORTS:
            mrange, _ = MountainRange.objects.get_or_create(name=rng_name)
            r, _ = Resort.objects.update_or_create(name=name, defaults=dict(
                city=city, state=st, mountain_range=mrange, nearest_metro=metros[metro],
                miles_to_nearest_metro=miles, base_elev_ft=base, summit_elev_ft=summit,
                skiable_acres=acres, num_lifts=lifts))
            r.passes.set([passes[p] for p in ps])
            for season, inches in zip(SEASONS, SNOWFALL[name]):
                SeasonSnowfall.objects.update_or_create(resort=r, season=season, defaults=dict(
                    total_snowfall_in=inches))
            for m in range(1, 13):
                if name in TEMPS:
                    high, low = TEMPS[name][m - 1]
                else:   # no full source found (Breckenridge): approximate curve
                    high, low = monthly_temp(m, jan[0], jul[0]), monthly_temp(m, jan[1], jul[1])
                MonthlyClimate.objects.update_or_create(resort=r, month=m, defaults=dict(
                    avg_high_f=high, avg_low_f=low))
            resorts.append(r)

        start = date(2027, 12, 1)   # hypothetical 2027-28 season: Dec 1, 2027 - Apr 15, 2028
        for _ in range(opts["days"]):
            resort = rng.choice(resorts)
            cond = rng.choice(conds)
            runs = rng.randint(6, 28)
            bonus = 1 if cond.name in ("Powder", "Packed Powder") else (-1 if cond.name in ("Icy", "Crud") else 0)
            day = SkiDay.objects.create(
                date=start + timedelta(days=rng.randint(0, 136)),
                resort=resort, condition=cond, runs=runs,
                vertical_skied_ft=int(runs * resort.vertical_ft * rng.uniform(0.35, 0.6)),
                rating=max(1, min(5, rng.randint(3, 4) + bonus)),
            )
            day.companions.set(rng.sample(friends, rng.randint(0, 3)))
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Resort.objects.count()} resorts, {SeasonSnowfall.objects.count()} snowfall rows, "
            f"{MonthlyClimate.objects.count()} climate rows, {SkiDay.objects.count()} ski days."))