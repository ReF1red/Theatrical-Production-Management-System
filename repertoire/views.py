from django.db.models import Q
from django.conf import settings
from django.contrib.auth.decorators import permission_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import DetailView
from django.utils.decorators import method_decorator

from homepage.data import orm_view
from theatre.utils import DataMixin

from . import legacy_views
from .forms import ProductionPosterForm
from .models import Actor, Production


@orm_view(legacy_views.productions)
def productions(request):
    genre = request.GET.get('genre', '').strip()
    query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'premiere')
    ordering = {'premiere': ('premiere_date', 'pk'), 'title': ('title', 'pk')}
    if sort not in ordering or len(query) > 256 or len(genre) > 100:
        return render(request, '400.html', status=400)
    items = Production.objects.all()
    if genre:
        items = items.filter(genre=genre)
    if query:
        items = items.filter(
            Q(title__icontains=query) | Q(author__icontains=query)
            | Q(genre__icontains=query),
        )
    return render(request, 'repertoire/production_list.html', {
        'title': 'Репертуар', 'section': 'productions',
        'productions': items.order_by(*ordering[sort]),
        'genre': genre, 'q': query, 'sort': sort,
        'genres': Production.objects.order_by('genre').values_list(
            'genre', flat=True,
        ).distinct(),
    })


@method_decorator(orm_view(legacy_views.production_detail), name='dispatch')
class ProductionDetailView(DataMixin, DetailView):
    model = Production
    template_name = 'repertoire/production_detail.html'
    context_object_name = 'production'
    pk_url_kwarg = 'production_id'
    extra_context = {'section': 'productions'}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        production = self.object
        roles = []
        for role in production.roles.all():
            actors = Actor.objects.filter(
                gender=role.required_gender,
                age__range=(role.min_age, role.max_age),
            ).values_list('name', flat=True)
            roles.append({'role': role, 'actors': actors})
        return self.get_mixin_context(
            context, title=production.title, roles=roles,
            shows=production.shows.all(),
            readiness=[
                ('Репетиции', production.rehearsals_done),
                ('Костюмы', production.costumes_ready),
                ('Декорации', production.scenery_ready),
            ],
        )


class ProductionSlugView(ProductionDetailView):
    def dispatch(self, request, *args, **kwargs):
        if settings.DATA_SOURCE != 'orm':
            raise Http404
        return super().dispatch(request, *args, **kwargs)


@require_http_methods(['GET', 'HEAD', 'POST'])
@permission_required('repertoire.change_production', login_url='admin:login')
def edit_poster(request, production_id):
    if settings.DATA_SOURCE != 'orm':
        raise Http404
    production = get_object_or_404(Production, pk=production_id)
    form = ProductionPosterForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=production,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect(production)
    return render(request, 'repertoire/poster_form.html', {
        'title': 'Афиша постановки', 'section': 'productions',
        'production': production, 'form': form,
    })
