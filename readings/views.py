from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from lunar_python import Solar

from profiles.models import BirthProfile
from profiles.services.bazi import calculate_birth_reading
from profiles.services.chart_analysis import build_chart_analysis
from profiles.services.elements import analyze_five_elements

from .forms import PublicRatingForm
from .models import Rating


@login_required
def dashboard(request):
    try:
        profile = request.user.birth_profile
    except BirthProfile.DoesNotExist:
        messages.info(request, "Add your birth details to view your readings.")
        return redirect("profiles:edit_profile")

    reading = calculate_birth_reading(profile)
    analysis = build_chart_analysis(profile)
    birth_time = profile.birth_time
    solar = Solar.fromYmdHms(
        profile.birth_date.year,
        profile.birth_date.month,
        profile.birth_date.day,
        birth_time.hour if birth_time else 12,
        birth_time.minute if birth_time else 0,
        birth_time.second if birth_time else 0,
    )
    eight_char = solar.getLunar().getEightChar()
    eight_char.setSect(2)
    elements = analyze_five_elements(
        eight_char,
        include_hour=bool(birth_time),
    )

    return render(
        request,
        "readings/dashboard.html",
        {
            "profile": profile,
            "reading": reading,
            "elements": elements,
            **analysis,
        },
    )


@require_http_methods(["GET", "POST"])
def submit_rating(request):
    form = PublicRatingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        rating = form.save(commit=False)
        if request.user.is_authenticated:
            rating.user = request.user
        rating.save()
        messages.success(request, "Thank you for sharing your rating.")
        return redirect("readings:reviews_list")

    return render(request, "readings/rate.html", {"form": form})


def reviews_list(request):
    ratings = Rating.objects.filter(is_visible=True)
    stats = ratings.aggregate(average=Avg("stars"), count=Count("id"))
    return render(
        request,
        "readings/reviews.html",
        {
            "ratings": ratings[:50],
            "average": round(stats["average"] or 0, 1),
            "review_count": stats["count"],
        },
    )
