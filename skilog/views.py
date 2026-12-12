from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count, Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ReportFilterForm, SkiDayForm
from .models import Resort, SkiDay



# ---------------- Resort facts (mountain range, metro, climate, snowfall) ----------------

def resort_list(request):
    # SELECT resort.*, AVG(snowfall.total_snowfall_in) ... LEFT JOIN seasonsnowfall GROUP BY resort.id
    resorts = (Resort.objects.select_related("mountain_range", "nearest_metro")
               .prefetch_related("passes")
               .annotate(avg_snowfall=Avg("snowfall_seasons__total_snowfall_in")))
    return render(request, "skilog/resort_list.html", {"resorts": resorts})


def resort_detail(request, pk):
    resort = get_object_or_404(
        Resort.objects.select_related("mountain_range", "nearest_metro").prefetch_related("passes"), pk=pk)
    return render(request, "skilog/resort_detail.html", {
        "resort": resort,
        "climate": resort.monthly_climate.all(),     # WHERE resort_id = %s ORDER BY month
        "snowfall": resort.snowfall_seasons.all(),   # WHERE resort_id = %s ORDER BY season
        "ski_days": resort.ski_days.select_related("condition"),
    })


# ---------------- Requirement 1: insert / update / delete SkiDay ----------------

def skiday_list(request):
    # SELECT ... FROM skilog_skiday JOIN skilog_resort JOIN skilog_snowcondition ORDER BY date DESC
    days = SkiDay.objects.select_related("resort", "condition").prefetch_related("companions")
    return render(request, "skilog/skiday_list.html", {"days": days})


def skiday_create(request):
    form = SkiDayForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():      # SkiDay row + companion rows saved together
            day = form.save()           # INSERT INTO skilog_skiday ...; INSERT INTO skilog_skiday_companions ...
        messages.success(request, f"Added {day}.")
        return redirect("skiday_list")
    return render(request, "skilog/skiday_form.html", {"form": form, "title": "Add ski day"})


def skiday_update(request, pk):
    day = get_object_or_404(SkiDay, pk=pk)
    form = SkiDayForm(request.POST or None, instance=day)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            day = form.save()           # UPDATE skilog_skiday ...; companions rows deleted/inserted as needed
        messages.success(request, f"Updated {day}.")
        return redirect("skiday_list")
    return render(request, "skilog/skiday_form.html", {"form": form, "title": f"Edit {day}"})


def skiday_delete(request, pk):
    day = get_object_or_404(SkiDay, pk=pk)
    if request.method == "POST":
        label = str(day)
        day.delete()                    # DELETE companion rows, then DELETE FROM skilog_skiday WHERE id = %s
        messages.success(request, f"Deleted {label}.")
        return redirect("skiday_list")
    return render(request, "skilog/skiday_confirm_delete.html", {"day": day})


# ---------------- Requirement 2: filtered report with statistics ----------------

def report(request):
    form = ReportFilterForm(request.GET or None)
    days = SkiDay.objects.select_related("resort", "condition").prefetch_related("companions")

    if form.is_valid():
        f = form.cleaned_data
        # Each filter adds a parameterized WHERE clause (values are bound, never pasted into SQL).
        if f["start_date"]:
            days = days.filter(date__gte=f["start_date"])
        if f["end_date"]:
            days = days.filter(date__lte=f["end_date"])
        if f["resort"]:
            days = days.filter(resort=f["resort"])
        if f["ski_pass"]:
            days = days.filter(resort__passes=f["ski_pass"])
        if f["mountain_range"]:
            days = days.filter(resort__mountain_range=f["mountain_range"])
        if f["nearest_metro"]:
            days = days.filter(resort__nearest_metro=f["nearest_metro"])
        if f["condition"]:
            days = days.filter(condition=f["condition"])
        if f["friend"]:
            days = days.filter(companions=f["friend"])
        if f["min_rating"]:
            days = days.filter(rating__gte=f["min_rating"])
        if f["max_rating"]:
            days = days.filter(rating__lte=f["max_rating"])
        days = days.distinct()

    # One aggregate query: SELECT COUNT(*), SUM(...), AVG(...) ... WHERE <same filters>
    stats = days.aggregate(
        num_days=Count("id", distinct=True),
        total_vertical=Sum("vertical_skied_ft"),
        total_runs=Sum("runs"),
        avg_runs=Avg("runs"),
        avg_vertical=Avg("vertical_skied_ft"),
        avg_rating=Avg("rating")
    )
    # Breakdown by resort for the same filtered rows
    by_resort = (days.values("resort__name")
                 .annotate(n=Count("id", distinct=True), vert=Sum("vertical_skied_ft"), rating=Avg("rating"))
                 .order_by("-n", "resort__name"))

    return render(request, "skilog/report.html", {
        "form": form, "days": days, "stats": stats, "by_resort": by_resort,
        "sql": str(days.query),   # shown on the page so the demo can display the generated query
    })
