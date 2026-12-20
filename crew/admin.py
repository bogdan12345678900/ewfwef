from django.contrib import admin
from django.utils.html import format_html

from .models import Application, CrewRequest, Rank, Vacancy, VesselType

ADMIN_PAGE_SIZE = 24


@admin.action(description="Отметить выбранные как обработанные")
def mark_processed(modeladmin, request, queryset):
    updated = queryset.update(processed=True)
    modeladmin.message_user(request, f"Обработано записей: {updated}")


@admin.action(description="Снять отметку «обработано»")
def mark_unprocessed(modeladmin, request, queryset):
    updated = queryset.update(processed=False)
    modeladmin.message_user(request, f"Возвращено в работу: {updated}")


@admin.register(VesselType)
class VesselTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "kind"]
    list_editable = ["kind"]
    search_fields = ["name"]
    list_per_page = ADMIN_PAGE_SIZE


@admin.register(Rank)
class RankAdmin(admin.ModelAdmin):
    list_display = ["name", "department", "vacancy_count"]
    list_filter = ["department"]
    list_editable = ["department"]
    search_fields = ["name"]
    list_per_page = ADMIN_PAGE_SIZE

    @admin.display(description="Вакансий")
    def vacancy_count(self, obj):
        return obj.vacancies.count()


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = ["rank", "vessel_type", "vessel_name", "salary_usd", "joining_port", "joining_date", "is_active"]
    list_display_links = ["rank"]
    list_filter = ["is_active", "vessel_type", "rank__department", "joining_date"]
    list_editable = ["is_active"]
    list_select_related = ["rank", "vessel_type"]
    search_fields = ["rank__name", "vessel_name", "joining_port", "flag"]
    date_hierarchy = "joining_date"
    list_per_page = ADMIN_PAGE_SIZE
    readonly_fields = ["photo_preview", "created_at"]
    fieldsets = [
        ("Судно и должность", {"fields": ["rank", "vessel_type", "vessel_name", "flag", "photo", "photo_preview"]}),
        ("Условия", {"fields": ["salary_usd", "contract_months", "min_experience", "joining_port", "joining_date"]}),
        ("Описание", {"fields": ["requirements", "is_active", "created_at"]}),
    ]

    @admin.display(description="Превью фото")
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="max-height:140px;border-radius:8px">', obj.photo.url)
        return "Фото не загружено — будет иллюстрация по типу судна"


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["full_name", "rank", "experience_years", "phone", "email", "created_at", "processed"]
    list_display_links = ["full_name"]
    list_filter = ["processed", "rank__department", "rank", "created_at"]
    list_editable = ["processed"]
    list_select_related = ["rank", "vacancy"]
    search_fields = ["full_name", "email", "phone", "certificates"]
    date_hierarchy = "created_at"
    readonly_fields = ["created_at"]
    list_per_page = ADMIN_PAGE_SIZE
    actions = [mark_processed, mark_unprocessed]


@admin.register(CrewRequest)
class CrewRequestAdmin(admin.ModelAdmin):
    list_display = ["company", "contact_person", "vessel_type", "email", "created_at", "processed"]
    list_display_links = ["company"]
    list_filter = ["processed", "vessel_type", "created_at"]
    list_editable = ["processed"]
    list_select_related = ["vessel_type"]
    search_fields = ["company", "contact_person", "email", "crew_needed"]
    date_hierarchy = "created_at"
    readonly_fields = ["created_at"]
    list_per_page = ADMIN_PAGE_SIZE
    actions = [mark_processed, mark_unprocessed]
