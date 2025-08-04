from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView
from django.db.models import Q, Count
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse
from django.conf import settings
from django.http import HttpResponseRedirect
from .models import Article, Category, UserPreference, ReadingHistory, SummaryFeedback, ArticleRating
from .forms import PreferenceForm
from .utils import generate_summary, text_to_speech
import os

@login_required
def generate_summary_view(request, pk):
    article = get_object_or_404(Article, pk=pk)
    num_lines = int(request.POST.get("summary_lines", 5))
    if article.summary:
        short_summary = generate_summary(article.summary, num_sentences=num_lines)
        article.short_summary = short_summary
        article.audio_url = text_to_speech(short_summary, article.pk)
        article.save()
        messages.success(request, "Summary and audio generated.")
    else:
        messages.warning(request, "Summary not available.")
    return redirect('news:article_detail', pk=pk)

@login_required
def generate_audio(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if article.short_summary:
        # Generate audio file for short summary only
        article.audio_url = text_to_speech(article.short_summary, article.pk)
        article.save()
        return JsonResponse({"status": "success", "audio_url": article.audio_url})
    return JsonResponse({"status": "error", "message": "No short summary to generate audio."})

@login_required
@require_POST
def feedback_view(request, pk):
    article = get_object_or_404(Article, pk=pk)
    val = request.POST.get('is_helpful') == 'true'
    SummaryFeedback.objects.update_or_create(
        user=request.user, article=article, defaults={'is_helpful': val}
    )
    messages.success(request, "Feedback submitted.")
    return redirect('news:article_detail', pk=pk)

@login_required
def preference_view(request):
    preference, created = UserPreference.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = PreferenceForm(request.POST, instance=preference)
        if form.is_valid():
            form.save()
            return redirect('news:personalized_feed')
    else:
        form = PreferenceForm(instance=preference)
    return render(request, 'news/preferences.html', {'form': form})

@method_decorator(login_required, name='dispatch')
class PersonalizedFeedView(ListView):
    model = Article
    template_name = 'news/personalized_feed.html'
    context_object_name = 'articles'

    def get_queryset(self):
        user = self.request.user
        read_article_ids = ReadingHistory.objects.filter(user=user).values_list('article_id', flat=True)
        preference = UserPreference.objects.filter(user=user).first()
        if preference and preference.preferred_categories.exists():
            return Article.objects.filter(
                category__in=preference.preferred_categories.all()
            ).exclude(id__in=read_article_ids).order_by('-published_date')
        return Article.objects.none()

class ArticleListView(ListView):
    model = Article
    template_name = 'news/article_list.html'
    context_object_name = 'articles'
    ordering = ['-published_date']
    paginate_by = 4

    def get_queryset(self):
        queryset = super().get_queryset()
        cat = self.request.GET.get('category')
        q = self.request.GET.get('q')

        if cat and cat != 'All':
            queryset = queryset.filter(category__name=cat)
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Annotate categories with article counts
        categories = Category.objects.annotate(article_count=Count('articles'))

        context['categories'] = categories
        context['current_category'] = self.request.GET.get('category', 'All')
        context['search_query'] = self.request.GET.get('q', "")
        return context

class ArticleDetailView(DetailView):
    model = Article
    template_name = 'news/article_detail.html'

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        ReadingHistory.objects.get_or_create(user=request.user, article=self.get_object())
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = self.get_object()
        context['helpful_count'] = SummaryFeedback.objects.filter(article=article, is_helpful=True).count()
        context['not_helpful_count'] = SummaryFeedback.objects.filter(article=article, is_helpful=False).count()
        return context

@login_required
@require_POST
def rate_article(request, pk):
    article = get_object_or_404(Article, pk=pk)
    rating = request.POST.get("rating")
    if rating and rating.isdigit():
        ArticleRating.objects.update_or_create(user=request.user, article=article, defaults={'rating': int(rating)})
    return redirect('news:article_detail', pk=pk)
