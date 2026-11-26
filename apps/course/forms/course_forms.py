from django import forms
from django.db.models import Q

from apps.course.models import Course
from apps.course.models import Subject


class CourseForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CourseForm, self).__init__(*args, **kwargs)
        usuario = (kwargs.get("initial") or {}).get("usuario")
        if usuario is not None:
            subjects = Subject.objects.filter(user=usuario)
            if self.instance and self.instance.pk and self.instance.subject_id:
                subjects = subjects.filter(
                    Q(active=True) | Q(pk=self.instance.subject_id)
                )
            else:
                subjects = subjects.filter(active=True)
            self.fields["subject"].queryset = subjects

    class Meta:
        model = Course
        fields = ["title", "description", "subject", "active"]
        widgets = {
            "description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Um resumo curto sobre o que este curso aborda...",
                }
            ),
        }

        labels = {
            "title": ("Título"),
            "description": ("Descrição"),
            "subject": ("Assunto"),
            "active": ("Curso ativo"),
        }
