from django import forms

from apps.course.models import Course
from apps.course.models import Note


class NoteForm(forms.ModelForm):

    def __init__(self, *args, user=None, **kwargs):
        super(NoteForm, self).__init__(*args, **kwargs)
        if user is not None:
            self.fields["course"].queryset = Course.objects.filter(
                user=user
            ).order_by("title")

    class Meta:
        model = Note
        fields = ["title", "course", "order", "content", "active"]
        widgets = {
            "content": forms.Textarea(
                attrs={"id": "id_content", "rows": 20, "cols": 80}
            )
        }
        labels = {
            "title": ("Título"),
            "course": ("Curso"),
            "order": ("Ordem"),
            "content": ("Conteúdo"),
            "active": ("Anotação ativa"),
        }
