from django.urls import path

from apps.course.views.course_views import (
    CourseArchive,
    CourseCreate,
    CourseDelete,
    CourseDetail,
    CourseList,
    CourseUpdate,
)

urlpatterns = [
    path("courses/", CourseList.as_view(), name="courses"),
    path("course/create/", CourseCreate.as_view(), name="course-create"),
    path("course/<int:pk>/", CourseDetail.as_view(), name="course-detail"),
    path(
        "course/<int:pk>/archive/",
        CourseArchive.as_view(),
        name="course-archive",
    ),
    path("course/update/<int:pk>/", CourseUpdate.as_view(), name="course-update"),
    path("course/delete/<int:pk>/", CourseDelete.as_view(), name="course-delete"),
]
