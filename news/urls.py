from django.urls import path
from .views import (
    ArticleListView, ArticleDetailView, generate_summary_view, generate_audio,
    feedback_view, preference_view, PersonalizedFeedView, rate_article
)

app_name = 'news'

urlpatterns = [
    path('', ArticleListView.as_view(), name='article_list'),
    path('articles/<int:pk>/', ArticleDetailView.as_view(), name='article_detail'),
    path('articles/<int:pk>/generate-summary/', generate_summary_view, name='generate_summary'),
    path('articles/<int:pk>/generate-audio/', generate_audio, name='generate_audio'),
    path('articles/<int:pk>/feedback/', feedback_view, name='feedback'),
    path('articles/<int:pk>/rate/', rate_article, name='rate_article'),
    path('preferences/', preference_view, name='preference'),
    path('personalized_feed/', PersonalizedFeedView.as_view(), name='personalized_feed'),
]
