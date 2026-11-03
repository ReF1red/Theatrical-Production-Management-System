from datetime import date

from django.shortcuts import get_object_or_404, render

from homepage.data import orm_view

from . import legacy_views
from .models import Show


@orm_view(legacy_views.shows)
def shows(request):
    return render(request, 'performances/show_list.html', {
        'title': 'Показы', 'section': 'shows',
        'shows': Show.objects.with_availability(),
    })


@orm_view(legacy_views.available)
def available(request):
    selected = request.GET.get('date', '')
    error = ''
    rows = []
    if selected:
        try:
            parsed = date.fromisoformat(selected)
            if parsed.isoformat() != selected:
                raise ValueError
        except ValueError:
            error = 'Укажите дату в формате ГГГГ-ММ-ДД.'
        else:
            rows = Show.objects.with_availability().filter(
                datetime__date=parsed, available__gt=0,
            )
    return render(request, 'performances/available.html', {
        'title': 'Свободные места', 'section': 'available',
        'selected_date': selected, 'shows': rows, 'error': error,
    }, status=400 if error else 200)


@orm_view(legacy_views.show_detail)
def show_detail(request, show_id):
    show = get_object_or_404(Show.objects.with_availability(), pk=show_id)
    return render(request, 'performances/show_detail.html', {
        'title': show.title, 'section': 'shows', 'show': show,
        'available': show.available,
    })
