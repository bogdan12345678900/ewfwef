from datetime import date, timedelta
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .forms import ApplicationForm, CrewRequestForm
from .models import Application, CrewRequest, Department, Rank, Vacancy, VesselKind, VesselType


class VacancyPaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rank = Rank.objects.create(name="Тестовая должность", department=Department.DECK)
        cls.vtype = VesselType.objects.create(name="Тестовый тип", kind=VesselKind.BULK)
        for i in range(50):
            Vacancy.objects.create(
                rank=cls.rank, vessel_type=cls.vtype, salary_usd=3000 + i,
                joining_port="Одесса", joining_date=date.today() + timedelta(days=i),
            )

    def test_first_page_has_24_items(self):
        response = Client().get(reverse("vacancy_list"))
        self.assertEqual(len(response.context["vacancies"]), 24)
        self.assertEqual(response.context["total"], 50)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 3)

    def test_last_page_has_remaining_items(self):
        response = Client().get(reverse("vacancy_list"), {"page": 3})
        self.assertEqual(len(response.context["vacancies"]), 2)

    def test_invalid_page_falls_back_to_last(self):
        response = Client().get(reverse("vacancy_list"), {"page": 999})
        self.assertEqual(response.context["page_obj"].number, 3)

    def test_pagination_keeps_filters(self):
        response = Client().get(reverse("vacancy_list"), {"min_salary": 3010, "page": 2})
        self.assertEqual(response.context["total"], 40)
        self.assertNotIn("page=", response.context["query_no_page"])
        self.assertIn("min_salary=3010", response.context["query_no_page"])
        self.assertContains(response, "min_salary=3010&amp;page=1")


class ApplicationFormValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rank = Rank.objects.create(name="Матрос", department=Department.DECK)

    def _data(self, **overrides):
        data = {
            "rank": self.rank.pk, "full_name": "Петренко Олег", "email": "oleg@example.com",
            "phone": "+380 67 123 45 67", "experience_years": 3, "certificates": "", "message": "",
        }
        data.update(overrides)
        return data

    def test_valid_form(self):
        self.assertTrue(ApplicationForm(self._data()).is_valid())

    def test_full_name_needs_two_words(self):
        form = ApplicationForm(self._data(full_name="Петренко"))
        self.assertIn("full_name", form.errors)

    def test_bad_phone_rejected(self):
        form = ApplicationForm(self._data(phone="abc"))
        self.assertIn("phone", form.errors)

    def test_cv_wrong_extension_rejected(self):
        cv = SimpleUploadedFile("resume.exe", b"data")
        form = ApplicationForm(self._data(), {"cv": cv})
        self.assertIn("cv", form.errors)

    def test_cv_too_large_rejected(self):
        cv = SimpleUploadedFile("resume.pdf", b"0" * (5 * 1024 * 1024 + 1))
        form = ApplicationForm(self._data(), {"cv": cv})
        self.assertIn("cv", form.errors)

    def test_cv_pdf_accepted(self):
        cv = SimpleUploadedFile("resume.pdf", b"%PDF-1.4 test")
        self.assertTrue(ApplicationForm(self._data(), {"cv": cv}).is_valid())

    def test_experience_limit(self):
        form = ApplicationForm(self._data(experience_years=80))
        self.assertIn("experience_years", form.errors)


class CrewRequestFormValidationTests(TestCase):
    def test_short_description_rejected(self):
        vtype = VesselType.objects.create(name="Тип", kind=VesselKind.GENERAL)
        form = CrewRequestForm({
            "company": "Компания", "contact_person": "Иван", "email": "a@b.c", "phone": "",
            "vessel_type": vtype.pk, "crew_needed": "мало",
        })
        self.assertIn("crew_needed", form.errors)


class SeedDataTests(TestCase):
    def test_every_table_has_20_to_30_rows(self):
        call_command("seed_demo", "--force", stdout=StringIO())
        for model in (VesselType, Rank, Vacancy, Application, CrewRequest):
            count = model.objects.count()
            self.assertTrue(20 <= count <= 30, f"{model.__name__}: {count}")


class PagesSmokeTests(TestCase):
    def test_public_pages_return_200(self):
        for name in ("home", "vacancy_list", "apply", "shipowners"):
            self.assertEqual(Client().get(reverse(name)).status_code, 200, name)


class AdminSmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth.models import User
        cls.user = User.objects.create_superuser("admin", "admin@example.com", "pass-123456")
        call_command("seed_demo", "--force", stdout=StringIO())

    def test_admin_changelists_open(self):
        client = Client()
        client.force_login(self.user)
        for model in ("vesseltype", "rank", "vacancy", "application", "crewrequest"):
            response = client.get(f"/admin/crew/{model}/")
            self.assertEqual(response.status_code, 200, model)

    def test_mark_processed_action(self):
        client = Client()
        client.force_login(self.user)
        ids = list(Application.objects.values_list("pk", flat=True)[:3])
        response = client.post("/admin/crew/application/", {
            "action": "mark_processed", "_selected_action": ids,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Application.objects.filter(pk__in=ids, processed=True).count(), 3)
