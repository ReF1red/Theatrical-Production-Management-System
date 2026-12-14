class DataMixin:
    title_page = None
    paginate_by = 10
    extra_context = None

    def get_mixin_context(self, context, **kwargs):
        if self.title_page:
            context['title'] = self.title_page
        context.update(kwargs)
        return context

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(super().get_context_data(**kwargs))

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(
            queryset, page_size, orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        number = (self.kwargs.get(self.page_kwarg)
                  or self.request.GET.get(self.page_kwarg))
        page = paginator.get_page(number)
        return paginator, page, page.object_list, page.has_other_pages()
