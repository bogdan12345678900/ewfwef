import re
from pathlib import Path

from django import forms

from .models import Application, CrewRequest, Rank, VesselType

PHONE_RE = re.compile(r"^\+?[0-9\s()\-]{7,30}$")
CV_EXTENSIONS = (".pdf", ".doc", ".docx")
CV_MAX_BYTES = 5 * 1024 * 1024


def validate_phone(value):
    value = (value or "").strip()
    if not PHONE_RE.match(value):
        raise forms.ValidationError("Укажите телефон в формате +380 XX XXX XX XX (только цифры, пробелы и скобки).")
    if sum(ch.isdigit() for ch in value) < 7:
        raise forms.ValidationError("В телефоне должно быть не меньше 7 цифр.")
    return value


class VacancyFilterForm(forms.Form):
    rank = forms.ModelChoiceField(Rank.objects.all(), required=False, empty_label="Любая должность", label="Должность")
    vessel_type = forms.ModelChoiceField(VesselType.objects.all(), required=False, empty_label="Любой тип судна", label="Тип судна")
    min_salary = forms.IntegerField(required=False, min_value=0, label="Оклад от, USD",
                                    widget=forms.NumberInput(attrs={"placeholder": "например, 3000"}))


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["rank", "full_name", "email", "phone", "experience_years", "certificates", "cv", "message"]
        widgets = {
            "certificates": forms.Textarea(attrs={"rows": 3}),
            "message": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name.split(" ")) < 2:
            raise forms.ValidationError("Укажите фамилию и имя.")
        return name

    def clean_phone(self):
        return validate_phone(self.cleaned_data["phone"])

    def clean_experience_years(self):
        years = self.cleaned_data["experience_years"]
        if years > 50:
            raise forms.ValidationError("Проверьте стаж: больше 50 лет не бывает.")
        return years

    def clean_cv(self):
        cv = self.cleaned_data.get("cv")
        if cv:
            if Path(cv.name).suffix.lower() not in CV_EXTENSIONS:
                raise forms.ValidationError("Резюме — файл PDF, DOC или DOCX.")
            if cv.size > CV_MAX_BYTES:
                raise forms.ValidationError("Файл больше 5 МБ. Уменьшите его или сохраните в PDF.")
        return cv


class CrewRequestForm(forms.ModelForm):
    class Meta:
        model = CrewRequest
        fields = ["company", "contact_person", "email", "phone", "vessel_type", "crew_needed"]
        widgets = {"crew_needed": forms.Textarea(attrs={"rows": 4})}

    def clean_company(self):
        return " ".join(self.cleaned_data["company"].split())

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        return validate_phone(phone) if phone else ""

    def clean_crew_needed(self):
        text = self.cleaned_data["crew_needed"].strip()
        if len(text) < 10:
            raise forms.ValidationError("Опишите потребность подробнее: должности и количество людей (не меньше 10 символов).")
        return text
