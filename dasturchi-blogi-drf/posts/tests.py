import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Post

User = get_user_model()
MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA)
class PostApiTests(APITestCase):
    """API testlari:  python manage.py test"""

    list_url = "/api/posts/"

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="Parol12345!", is_staff=False)
        cls.other = User.objects.create_user("vali", password="Parol12345!")
        cls.parent = Category.objects.create(name="Sinov guruhi")
        cls.item = Post.objects.create(category=cls.parent, owner=cls.user, title="DRF'da birinchi API'ni 15 daqiqada yozamiz", body="DRF'da birinchi API'ni 15 daqiqada yozamiz. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.", likes=42)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()  # throttling hisoblagichlarini har testdan oldin tozalaymiz

    def detail_url(self, pk):
        return f"{self.list_url}{pk}/"

    def payload(self):
        return {
            "category": self.parent.id,
            "title": 'Serializer va ModelSerializer farqi',
            "body": "Serializer va ModelSerializer farqi. Ushbu maqolada mavzuni oddiy misollar bilan ko'rib chiqamiz. Avval asosiy tushunchalarni tushuntiramiz, keyin amaliy qismga o'tamiz va oxirida xulosa qilamiz. Maqola maktab o'quvchilari va yangi boshlovchilar uchun yozilgan, shuning uchun murakkab atamalar izoh bilan berilgan.",
        }

    def test_list_is_public(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_create_requires_login(self):
        response = self.client.post(self.list_url, self.payload(), format="json")
        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_create(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(self.list_url, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(Post.objects.count(), 2)
        self.assertEqual(response.data["owner"], "ali")

    def test_search(self):
        response = self.client.get(self.list_url, {"search": "DRF'da"})
        self.assertEqual(len(response.data["results"]), 1)
        response = self.client.get(self.list_url, {"search": "yo'q-bunday-soz"})
        self.assertEqual(len(response.data["results"]), 0)

    def test_filter_by_category(self):
        empty = Category.objects.create(name="Bo'sh guruh")
        response = self.client.get(self.list_url, {"category": empty.id})
        self.assertEqual(len(response.data["results"]), 0)
        response = self.client.get(self.list_url, {"category": self.parent.id})
        self.assertEqual(len(response.data["results"]), 1)

    def test_other_user_cannot_delete(self):
        self.client.force_authenticate(self.other)
        response = self.client.delete(self.detail_url(self.item.id))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.user)
        response = self.client.delete(self.detail_url(self.item.id))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_partial_update(self):
        self.client.force_authenticate(self.user)
        response = self.client.patch(self.detail_url(self.item.id), {"title": "Yangilangan nom"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["title"], "Yangilangan nom")

    def test_like_action(self):
        url = f"{self.detail_url(self.item.id)}like/"
        self.assertIn(self.client.post(url).status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))
        self.client.force_authenticate(self.other)
        before = self.item.likes
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["likes"], before + 1)

    def test_validation_title(self):
        self.client.force_authenticate(self.user)
        data = self.payload()
        data["title"] = "ab"
        response = self.client.post(self.list_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)

    def test_jwt_login(self):
        response = self.client.post("/api/auth/token/", {"username": "ali", "password": "Parol12345!"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "ali")

    def test_register(self):
        data = {"username": "yangi_oquvchi", "password": "Kuchli-parol-2026"}
        response = self.client.post("/api/auth/register/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        weak = self.client.post("/api/auth/register/", {"username": "zaif", "password": "123"}, format="json")
        self.assertEqual(weak.status_code, status.HTTP_400_BAD_REQUEST)

    def test_docs_and_home_page(self):
        self.assertEqual(self.client.get("/api/schema/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/docs/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/redoc/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/").status_code, status.HTTP_200_OK)
