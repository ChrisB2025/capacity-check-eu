from django.urls import path

from web.jg import views

app_name = "jg"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("start/", views.start, name="start"),
    path("explore/", views.explore, name="explore"),
    path("explore/preview/", views.preview, name="preview"),
    path("explore/save/", views.save, name="save"),
    path("run/<str:run_id>/", views.run_detail, name="run"),
    path("run/<str:run_id>/country/<str:country>/", views.country, name="country"),
    path("run/<str:run_id>/regions/", views.regions_page, name="regions"),
    path("run/<str:run_id>/csv/<str:table>.csv", views.csv, name="csv"),
    path("assumptions/", views.assumption_list, name="assumptions"),
    path("evidence/", views.evidence_page, name="evidence"),
    path("reviews/", views.reviews_page, name="reviews"),
    path("glossary/", views.glossary, name="glossary"),
]
