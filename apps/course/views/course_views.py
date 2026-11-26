from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from apps.course.forms.course_forms import CourseForm
from apps.course.models.course import Course, Subject
from apps.course.models.note import Note


class CourseList(LoginRequiredMixin, ListView):
    model = Course
    context_object_name = "courses"
    template_name = "course/course_list.html"
    paginate_by = 9

    def get_queryset(self):
        courses = Course.objects.filter(user=self.request.user)

        archived = self.request.GET.get("archived") == "1"
        courses = courses.filter(active=not archived)

        subject_id = self.request.GET.get("subject")
        if subject_id:
            courses = courses.filter(subject_id=subject_id)

        query = self.request.GET.get("search")
        if query:
            courses = courses.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(subject__title__icontains=query)
            )

        return (
            courses.select_related("subject")
            .annotate(notes_count=Count("notes", distinct=True))
            .order_by("-updated_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        all_courses = Course.objects.filter(user=user)
        archived = self.request.GET.get("archived") == "1"

        context["subjects"] = (
            Subject.objects.filter(user=user, active=True)
            .annotate(
                course_count=Count(
                    "courses",
                    filter=Q(courses__active=not archived),
                    distinct=True,
                )
            )
            .order_by("title")
        )
        context["selected_subject"] = None
        subject_id = self.request.GET.get("subject")
        if subject_id:
            context["selected_subject"] = Subject.objects.filter(
                user=user, pk=subject_id
            ).first()

        context["archived"] = archived
        context["archived_count"] = all_courses.filter(active=False).count()
        context["stats"] = {
            "courses": all_courses.filter(active=True).count(),
            "notes": Note.objects.filter(
                user=user, course__active=True
            ).count(),
            "subjects": Subject.objects.filter(user=user, active=True).count(),
        }
        return context


class CourseDetail(LoginRequiredMixin, DetailView):
    model = Course
    context_object_name = "course"
    template_name = "course/course_detail.html"

    def get_queryset(self):
        return Course.objects.filter(user=self.request.user).select_related(
            "subject"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        notes = self.object.notes.order_by("order", "created_at")
        note_id = self.request.GET.get("note")
        selected_note = None
        if note_id:
            selected_note = notes.filter(pk=note_id).first()

        context["notes"] = notes
        context["selected_note"] = selected_note
        return context


class CourseArchive(LoginRequiredMixin, View):
    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk, user=request.user)
        course.active = not course.active
        course.save(update_fields=["active", "updated_at"])
        if course.active:
            messages.success(request, "O curso foi reativado com sucesso.")
        else:
            messages.success(request, "O curso foi arquivado com sucesso.")
        return redirect("course-detail", pk=course.pk)


class CourseCreate(LoginRequiredMixin, CreateView):
    model = Course
    template_name = "course/course_form.html"
    form_class = CourseForm

    def get_initial(self):
        initial = {"usuario": self.request.user}
        subject_id = self.request.GET.get("subject")
        if subject_id:
            try:
                initial["subject"] = Subject.objects.get(
                    pk=subject_id, user=self.request.user
                )
            except Subject.DoesNotExist:
                pass
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["pagina"] = "Novo Curso"
        return context

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "O curso foi criado com sucesso.")
        return super(CourseCreate, self).form_valid(form)

    def get_success_url(self):
        return reverse("course-detail", kwargs={"pk": self.object.pk})


class CourseUpdate(LoginRequiredMixin, UpdateView):
    model = Course
    template_name = "course/course_form.html"
    form_class = CourseForm

    def get_initial(self):
        return {"usuario": self.request.user}

    def form_valid(self, form):
        messages.success(self.request, "O curso foi alterado com sucesso.")
        return super(CourseUpdate, self).form_valid(form)

    def get_queryset(self):
        base_qs = super(CourseUpdate, self).get_queryset()
        return base_qs.filter(user=self.request.user)

    def get_success_url(self):
        return reverse("course-detail", kwargs={"pk": self.object.pk})


class CourseDelete(LoginRequiredMixin, DeleteView):
    model = Course
    context_object_name = "course"
    template_name = "course/course_confirm_delete.html"
    success_url = reverse_lazy("courses")

    def form_valid(self, form):
        messages.success(self.request, "O curso foi excluído com sucesso.")
        return super(CourseDelete, self).form_valid(form)

    def get_queryset(self):
        base_qs = super(CourseDelete, self).get_queryset()
        return base_qs.filter(user=self.request.user)
