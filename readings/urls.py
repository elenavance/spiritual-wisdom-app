from django.urls import path

from . import compatibility_views, feedback_views, other_person_views, views

app_name = "readings"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("love/", compatibility_views.love_compatibility, name="love_compatibility"),
    path("read-for-someone-else/", other_person_views.test_another_person, name="test_another_person"),
    path("feedback/", feedback_views.feedback, name="feedback"),
    path("rate/", views.submit_rating, name="submit_rating"),
    path("reviews/", views.reviews_list, name="reviews_list"),
]
