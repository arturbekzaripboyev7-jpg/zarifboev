"""
Demo ma'lumotlarni yaratadi:  python manage.py seed

Foydalanuvchilar: demo / demo12345 va ali / ali12345
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from posts.models import Category, Post

PARENTS = ["Dasturlash", "Ta'lim", "Texnologiya", 'Hayot tarzi']

# (qaysi ruknlar, maydonlar)
ROWS = [
    (0, {'title': "DRF'da birinchi API'ni 15 daqiqada yozamiz", "body": "DRF'da birinchi API'ni 15 daqiqada yozamiz. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 42}),
    (0, {'title': 'Serializer va ModelSerializer farqi', "body": "Serializer va ModelSerializer farqi. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 31}),
    (0, {'title': 'JWT qanday ishlaydi: oddiy tushuntirish', "body": "JWT qanday ishlaydi: oddiy tushuntirish. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 57}),
    (1, {'title': 'Imtihonga bir haftada tayyorlanish rejasi', "body": "Imtihonga bir haftada tayyorlanish rejasi. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 23}),
    (1, {'title': "Kod yozishni o'rganishda 5 ta xato", "body": "Kod yozishni o'rganishda 5 ta xato. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 38}),
    (2, {'title': "Sun'iy intellekt dasturchilarga qanday yordam beradi", "body": "Sun'iy intellekt dasturchilarga qanday yordam beradi. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 64}),
    (2, {'title': 'Bulutli hostinglar: Render va boshqalar', "body": "Bulutli hostinglar: Render va boshqalar. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 19}),
    (3, {'title': "Kompyuter oldida sog'lom o'tirish", "body": "Kompyuter oldida sog'lom o'tirish. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 12}),
    (3, {'title': 'Kunlik rejani qanday tuzish kerak', "body": "Kunlik rejani qanday tuzish kerak. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 27}),
    (0, {'title': 'Git va GitHub: eng kerakli buyruqlar', "body": "Git va GitHub: eng kerakli buyruqlar. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", "likes": 45}),
]


def make_user(username, password, is_staff=False):
    user, _ = get_user_model().objects.get_or_create(username=username, defaults={"is_staff": is_staff})
    user.set_password(password)
    user.save()
    return user


class Command(BaseCommand):
    help = "Demo ma'lumotlarni bazaga qo'shadi"

    def handle(self, *args, **options):
        # Admin panel uchun superfoydalanuvchi: parol kodda emas, muhit o'zgaruvchisida
        admin_password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        if admin_password and not get_user_model().objects.filter(username="admin").exists():
            get_user_model().objects.create_superuser("admin", password=admin_password)
            self.stdout.write("admin foydalanuvchisi yaratildi.")
        if Post.objects.exists():
            self.stdout.write("Ma'lumotlar allaqachon bor, hech narsa qo'shilmadi.")
            return
        demo = make_user("demo", "demo12345", is_staff=False)
        ali = make_user("ali", "ali12345")
        parents = [Category.objects.get_or_create(name=name)[0] for name in PARENTS]
        for i, (p, fields) in enumerate(ROWS):
            obj = Post(category=parents[p], owner=demo if i % 3 else ali, **fields)
            obj.save()
        self.stdout.write(self.style.SUCCESS(f"{len(ROWS)} ta yozuv qo'shildi."))
