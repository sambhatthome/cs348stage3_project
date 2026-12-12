from django import forms

from .models import Friend, MetroArea, MountainRange, Resort, SkiDay, SkiPass, SnowCondition


class SkiDayForm(forms.ModelForm):
    """Requirement 1 form. ModelForm builds the resort/condition drop-downs and the
    companion check-boxes from database querysets, so nothing is hard-coded."""

    class Meta:
        model = SkiDay
        fields = ["date", "resort", "condition", "runs", "vertical_skied_ft",
                  "rating", "companions", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "companions": forms.CheckboxSelectMultiple,
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {"vertical_skied_ft": "Vertical skied (ft)", "condition": "Snow condition"}


class ReportFilterForm(forms.Form):
    """Requirement 2 filter form. Every list option is loaded from the database."""
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    # SELECT ... FROM skilog_resort ORDER BY name
    resort = forms.ModelChoiceField(queryset=Resort.objects.all(), required=False,
                                    empty_label="All resorts")
    # SELECT ... FROM skilog_mountainrange ORDER BY name
    mountain_range = forms.ModelChoiceField(queryset=MountainRange.objects.all(), required=False,
                                            empty_label="All ranges", label="Mountain range")
    # SELECT ... FROM skilog_metroarea ORDER BY name
    nearest_metro = forms.ModelChoiceField(queryset=MetroArea.objects.all(), required=False,
                                           empty_label="All metros", label="Nearest metro")
    # SELECT ... FROM skilog_skipass ORDER BY name
    ski_pass = forms.ModelChoiceField(queryset=SkiPass.objects.all(), required=False,
                                      empty_label="All passes", label="Pass")
    # SELECT ... FROM skilog_snowcondition ORDER BY name
    condition = forms.ModelChoiceField(queryset=SnowCondition.objects.all(), required=False,
                                       empty_label="All conditions", label="Snow condition")
    friend = forms.ModelChoiceField(queryset=Friend.objects.all(), required=False,
                                    empty_label="Anyone", label="Skied with")
    min_rating = forms.IntegerField(required=False, min_value=1, max_value=5)
    max_rating = forms.IntegerField(required=False, min_value=1, max_value=5)

    def clean(self):
        data = super().clean()
        s, e = data.get("start_date"), data.get("end_date")
        if s and e and s > e:
            raise forms.ValidationError("Start date must be on or before end date.")
        lo, hi = data.get("min_rating"), data.get("max_rating")
        if lo and hi and lo > hi:
            raise forms.ValidationError("Min rating must be <= max rating.")
        return data