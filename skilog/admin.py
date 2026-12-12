from django.contrib import admin

from .models import (Friend, MetroArea, MonthlyClimate, MountainRange, Resort, SeasonSnowfall,
                     SkiDay, SkiPass, SnowCondition)

admin.site.register([Friend, MetroArea, MonthlyClimate, MountainRange, Resort, SeasonSnowfall,
                     SkiDay, SkiPass, SnowCondition])
