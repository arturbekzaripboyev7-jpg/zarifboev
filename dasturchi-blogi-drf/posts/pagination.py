from rest_framework.pagination import CursorPagination


class PostPagination(CursorPagination):
    """Kursor bilan sahifalash: tez-tez qo'shiladigan lenta uchun barqaror."""

    page_size = 5
    ordering = "-created"
