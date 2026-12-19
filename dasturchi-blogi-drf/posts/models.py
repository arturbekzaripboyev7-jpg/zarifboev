from django.conf import settings
from django.db import models


class Category(models.Model):
    """Ruknlar: maqolalarni guruhlash uchun."""

    name = models.CharField("Nomi", max_length=100, unique=True)

    class Meta:
        verbose_name = "Ruknlar"
        verbose_name_plural = "Ruknlar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Post(models.Model):
    """Maqola — loyihaning asosiy modeli."""

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE,
        related_name="posts", verbose_name="Ruknlar",
    )
    title = models.CharField("Sarlavha", max_length=200)
    body = models.TextField("Matn", blank=True)
    likes = models.PositiveIntegerField("Yoqtirishlar", default=0)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="posts", verbose_name="Qo'shgan foydalanuvchi",
    )
    created = models.DateTimeField("Qo'shilgan vaqti", auto_now_add=True)

    class Meta:
        verbose_name = "Maqola"
        verbose_name_plural = "Maqolalar"
        ordering = ["-created"]

    def __str__(self):
        return str(self.title)
