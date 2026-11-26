from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from apps.course.models import Course, Note, Subject


class NoteOrderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="notes-owner")
        cls.subject = Subject.objects.create(title="Programação", user=cls.user)
        cls.course = Course.objects.create(
            title="Python", subject=cls.subject, user=cls.user
        )
        cls.other_course = Course.objects.create(
            title="Django", subject=cls.subject, user=cls.user
        )
        cls.note = Note.objects.create(
            title="Introdução", course=cls.course, user=cls.user,
            order=4, content="Conteúdo",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def note_data(self, **overrides):
        data = {
            "title": "Nova anotação",
            "course": self.course.pk,
            "order": 2,
            "content": "Conteúdo",
            "active": True,
        }
        data.update(overrides)
        return data

    def test_create_suggests_next_order_for_selected_course(self):
        response = self.client.get(
            reverse("note-create"), {"course": self.course.pk}
        )
        self.assertEqual(response.context["form"]["order"].value(), 5)
        self.assertContains(response, 'name="order"')
        self.assertEqual(
            response.context["suggested_orders"][str(self.course.pk)], 5
        )

    def test_empty_course_starts_at_one(self):
        response = self.client.get(
            reverse("note-create"), {"course": self.other_course.pk}
        )
        self.assertEqual(response.context["form"]["order"].value(), 1)

    def test_create_without_selected_course_starts_at_one(self):
        response = self.client.get(reverse("note-create"))
        self.assertEqual(response.context["form"]["order"].value(), 1)

    def test_create_preserves_user_order(self):
        response = self.client.post(reverse("note-create"), self.note_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Note.objects.get(title="Nova anotação").order, 2)

    def test_update_shows_current_order(self):
        response = self.client.get(reverse("note-update", args=[self.note.pk]))
        self.assertEqual(response.context["form"]["order"].value(), 4)

    def test_update_preserves_user_order_when_course_changes(self):
        response = self.client.post(
            reverse("note-update", args=[self.note.pk]),
            self.note_data(course=self.other_course.pk, order=7),
        )
        self.assertEqual(response.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.order, 7)
        self.assertEqual(self.note.course, self.other_course)

    def test_invalid_form_preserves_submitted_order(self):
        response = self.client.post(
            reverse("note-create"), self.note_data(title="", order=9)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["order"].value(), "9")
        self.assertIn("title", response.context["form"].errors)

    def test_suggestions_do_not_include_other_users_notes(self):
        other_user = get_user_model().objects.create_user(username="other-owner")
        other_course = Course.objects.create(
            title="Outro curso", subject=self.subject, user=other_user
        )
        Note.objects.create(
            title="Privada", course=other_course, user=other_user,
            order=99, content="Conteúdo",
        )
        response = self.client.get(reverse("note-create"))
        self.assertNotIn(
            str(other_course.pk), response.context["suggested_orders"]
        )


class NoteReorderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="reorder-owner")
        cls.other_user = get_user_model().objects.create_user(username="reorder-other")
        subject = Subject.objects.create(title="Assunto", user=cls.user)
        cls.course = Course.objects.create(
            title="Curso", subject=subject, user=cls.user
        )
        cls.other_course = Course.objects.create(
            title="Outro curso", subject=subject, user=cls.other_user
        )
        cls.notes = [
            Note.objects.create(
                title=f"Anotação {index}", content="Conteúdo", order=index * 3,
                course=cls.course, user=cls.user,
            )
            for index in range(1, 4)
        ]
        cls.foreign_note = Note.objects.create(
            title="Privada", content="Conteúdo", order=10,
            course=cls.other_course, user=cls.other_user,
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse("note-reorder", args=[self.course.pk])
        self.ids = [note.pk for note in self.notes]

    def reorder(self, note_ids):
        return self.client.post(
            self.url, {"note_ids": note_ids}, content_type="application/json"
        )

    def assert_original_order(self):
        self.assertEqual(
            list(Note.objects.filter(course=self.course).order_by("pk")
                 .values_list("order", flat=True)),
            [3, 6, 9],
        )

    def test_reorder_saves_sequential_positions(self):
        response = self.reorder(self.ids[::-1])
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertEqual(
            list(Note.objects.filter(course=self.course).order_by("order")
                 .values_list("pk", "order")),
            [(self.ids[2], 1), (self.ids[1], 2), (self.ids[0], 3)],
        )
        self.foreign_note.refresh_from_db()
        self.assertEqual(self.foreign_note.order, 10)

    def test_rejects_incomplete_duplicate_or_foreign_ids(self):
        for ids in (
            self.ids[:-1],
            [self.ids[0], self.ids[0], self.ids[2]],
            [*self.ids[:2], self.foreign_note.pk],
            [],
            [*self.ids, 999999],
        ):
            with self.subTest(ids=ids):
                self.assertEqual(self.reorder(ids).status_code, 400)
                self.assert_original_order()

    def test_rejects_invalid_payloads(self):
        for payload in (
            "invalid", "null", "[]", '{}', '{"note_ids": "invalid"}',
            '{"note_ids": [true]}', '{"note_ids": [[1]]}',
        ):
            with self.subTest(payload=payload):
                response = self.client.post(
                    self.url, payload, content_type="application/json"
                )
                self.assertEqual(response.status_code, 400)
                self.assert_original_order()

    def test_cannot_reorder_another_users_course(self):
        response = self.client.post(
            reverse("note-reorder", args=[self.other_course.pk]),
            {"note_ids": [self.foreign_note.pk]}, content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        self.foreign_note.refresh_from_db()
        self.assertEqual(self.foreign_note.order, 10)

    def test_requires_login(self):
        self.client.logout()
        self.assertEqual(self.reorder(self.ids).status_code, 302)
        self.assert_original_order()

    def test_requires_post(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assert_original_order()

    def test_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(
            self.url, {"note_ids": self.ids}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)
        self.assert_original_order()

    def test_course_detail_includes_reorder_controls(self):
        response = self.client.get(reverse("course-detail", args=[self.course.pk]))
        self.assertContains(response, 'id="course-note-list"')
        self.assertContains(response, f'data-reorder-url="{self.url}"')
        self.assertContains(response, "course-note-handle")
        self.assertContains(response, "js/note_reorder.js")
