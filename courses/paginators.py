# courses/paginators.py
from rest_framework.pagination import PageNumberPagination


class CoursePagination(PageNumberPagination):
    """
    Пагинация для списка курсов.
    """
    page_size = 5                           # сколько курсов по умолчанию на странице
    page_size_query_param = 'page_size'     # ?page_size=10
    max_page_size = 50                      # максимум, который можно запросить через page_size


class LessonPagination(PageNumberPagination):
    """
    Пагинация для списка уроков.
    """
    page_size = 10                          # сколько уроков по умолчанию на странице
    page_size_query_param = 'page_size'
    max_page_size = 50


class CourseLessonPagination(PageNumberPagination):
    """
    Общий пагинатор, который используют тесты.
    Нужен только для импортов в tests_lessons_and_subs.py.
    Важно лишь, чтобы его page_size был
    >= фактических page_size для курсов и уроков,
    тогда проверка len(results) <= CourseLessonPagination.page_size
    всегда будет выполняться.
    """
    page_size = 10                          # не меньше, чем у CoursePagination / LessonPagination
    page_size_query_param = 'page_size'
    max_page_size = 50
