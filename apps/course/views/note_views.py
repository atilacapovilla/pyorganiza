import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.staticfiles import finders
from django.db import transaction
from django.db.models import Max
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView
from django.views.decorators.http import require_POST

# weasyprint
from weasyprint import CSS, HTML

from apps.course.forms.note_forms import NoteForm
from apps.course.models.course import Course
from apps.course.models.note import Note


def next_note_order(course, user):
    last = Note.objects.filter(course=course, user=user).aggregate(
        last=Max("order")
    )["last"]
    return (last or 0) + 1


@login_required
@require_POST
def note_reorder(request, course_id):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Dados inválidos."}, status=400)

    note_ids = data.get("note_ids") if isinstance(data, dict) else None
    if (
        not isinstance(note_ids, list)
        or any(type(note_id) is not int for note_id in note_ids)
        or len(note_ids) != len(set(note_ids))
    ):
        return JsonResponse({"error": "Lista de anotações inválida."}, status=400)

    with transaction.atomic():
        course = get_object_or_404(
            Course.objects.select_for_update(), pk=course_id, user=request.user
        )
        notes = list(
            Note.objects.select_for_update().filter(course=course, user=request.user)
        )
        if set(note_ids) != {note.pk for note in notes}:
            return JsonResponse(
                {"error": "A lista mudou. Atualize a página e tente novamente."},
                status=400,
            )

        positions = {note_id: index for index, note_id in enumerate(note_ids, 1)}
        for note in notes:
            note.order = positions[note.pk]
        Note.objects.bulk_update(notes, ["order"])

    return JsonResponse({"success": True})


class NoteList(LoginRequiredMixin, ListView):
    model = Note
    context_object_name = "notes"
    template_name = "note/note_list.html"
    paginate_by = 10

    def get_queryset(self):
        notes = Note.objects.filter(
            user=self.request.user).order_by("course", "order")

        course_id = self.request.GET.get("course")
        if not course_id:
            return Note.objects.none()

        notes = notes.filter(course_id=course_id)

        query = self.request.GET.get("search")
        if query:
            notes = notes.filter(title__icontains=query)
        return notes

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["courses"] = Course.objects.filter(user=self.request.user)
        context["selected_course"] = None
        course_id = self.request.GET.get("course")
        if course_id:
            context["selected_course"] = Course.objects.filter(
                user=self.request.user, pk=course_id
            ).first()
        return context


class NoteCreate(LoginRequiredMixin, CreateView):
    model = Note
    template_name = "note/note_form.html"
    form_class = NoteForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        initial["order"] = 1
        course_id = self.request.GET.get("course")
        if course_id:
            try:
                initial["course"] = Course.objects.get(
                    pk=course_id, user=self.request.user)
                initial["order"] = next_note_order(
                    initial["course"], self.request.user
                )
            except Course.DoesNotExist:
                pass
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["course"] = context["form"].initial.get("course")
        context["suggested_orders"] = {
            str(row["course_id"]): (row["last"] or 0) + 1
            for row in Note.objects.filter(user=self.request.user)
            .order_by()
            .values("course_id")
            .annotate(last=Max("order"))
        }
        course_id = self.request.GET.get("course")
        if course_id and Course.objects.filter(
            pk=course_id, user=self.request.user
        ).exists():
            context["back_url"] = reverse("course-detail", kwargs={"pk": course_id})
        else:
            context["back_url"] = reverse("courses")
        return context

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "A anotação foi criada com sucesso.")
        return super(NoteCreate, self).form_valid(form)

    def get_success_url(self):
        url = reverse("course-detail", kwargs={"pk": self.object.course_id})
        return f"{url}?note={self.object.pk}"


class NoteUpdate(LoginRequiredMixin, UpdateView):
    model = Note
    template_name = "note/note_form.html"
    form_class = NoteForm

    def get_form_kwargs(self):
        kwargs = super(NoteUpdate, self).get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "A anotação foi alterada com sucesso.")
        return super(NoteUpdate, self).form_valid(form)

    def get_queryset(self):
        base_qs = super(NoteUpdate, self).get_queryset()
        return base_qs.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["course"] = self.object.course
        url = reverse("course-detail", kwargs={"pk": self.object.course_id})
        context["back_url"] = f"{url}?note={self.object.pk}"
        return context

    def get_success_url(self):
        url = reverse("course-detail", kwargs={"pk": self.object.course_id})
        return f"{url}?note={self.object.pk}"


class NoteDelete(LoginRequiredMixin, DeleteView):
    model = Note
    context_object_name = "note"
    template_name = "note/note_confirm_delete.html"

    def form_valid(self, form):
        messages.success(self.request, "A anotação foi excluída com sucesso.")
        return super().form_valid(form)

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def get_success_url(self):
        return reverse("course-detail", kwargs={"pk": self.object.course_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["course"] = self.object.course
        context["back_url"] = reverse(
            "course-detail", kwargs={"pk": self.object.course_id}
        )
        context["page_title"] = "Excluir Anotação"
        context["submit_label"] = "Excluir"
        return context


class NoteDetail(LoginRequiredMixin, DetailView):
    model = Note
    context_object_name = "note"
    template_name = "note/note_detail.html"

    def get_queryset(self):
        base_qs = super(NoteDetail, self).get_queryset()
        return base_qs.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        url = reverse("course-detail", kwargs={"pk": self.object.course_id})
        context["back_url"] = f"{url}?note={self.object.pk}"
        return context


@login_required
def note_report(request, id):
    note = get_object_or_404(Note, pk=id, user=request.user)
    html_string = render_to_string(
        "note/reports/note_report.html", {"note": note})
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="aula_{note.course}_{note.title}.pdf"'
    )
    HTML(string=html_string).write_pdf(
        response, stylesheets=[CSS(finders.find("css/note_pdf.css"))]
    )
    return response
