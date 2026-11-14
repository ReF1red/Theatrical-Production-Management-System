from django.contrib import admin

from .models import Actor, Production, Role


class RoleInline(admin.TabularInline):
    model = Role
    extra = 0


@admin.register(Production)
class ProductionAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'genre', 'premiere_date')
    search_fields = ('title', 'author')
    list_filter = ('genre', 'rehearsals_done')
    ordering = ('title',)
    readonly_fields = ('slug',)
    inlines = (RoleInline,)
    list_per_page = 10


@admin.register(Actor)
class ActorAdmin(admin.ModelAdmin):
    list_display = ('name', 'gender', 'age')
    search_fields = ('name',)
    list_filter = ('gender',)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('title', 'production', 'required_gender',
                    'min_age', 'max_age')
    list_select_related = ('production',)
    search_fields = ('title', 'production__title')
