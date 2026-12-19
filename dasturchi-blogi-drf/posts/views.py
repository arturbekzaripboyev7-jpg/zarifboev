from django.db.models import Count, F
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Category, Post
from .pagination import PostPagination
from .permissions import IsOwnerOrReadOnly
from .serializers import CategorySerializer, PostSerializer, RegisterSerializer, UserSerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """Ruknlar ro'yxati. Yangilari admin panel orqali qo'shiladi."""

    queryset = Category.objects.annotate(posts_count=Count("posts"))
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


class PostViewSet(viewsets.ModelViewSet):
    """Maqolalar: ro'yxat, qidiruv, filtr va CRUD amallari."""

    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    pagination_class = PostPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["category"]
    search_fields = ["title", "category__name"]

    def get_queryset(self):
        queryset = Post.objects.select_related("category", "owner")
        return queryset

    def perform_create(self, serializer):
        # Yangi yozuv egasi — so'rov yuborgan foydalanuvchi
        serializer.save(owner=self.request.user)

    def get_throttles(self):
        # "like" amali uchun alohida cheklov: daqiqasiga 30 ta
        if self.action == "like":
            self.throttle_scope = "actions"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, pk=None):
        """"Yoqtirishlar" sonini bittaga oshiradi (POST /api/posts/<id>/like/)."""
        obj = self.get_object()
        Post.objects.filter(pk=obj.pk).update(likes=F("likes") + 1)
        obj.refresh_from_db()
        return Response(self.get_serializer(obj).data)


class MeView(APIView):
    """Tizimga kirgan foydalanuvchi haqida ma'lumot."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class RegisterView(generics.CreateAPIView):
    """Yangi foydalanuvchini ro'yxatdan o'tkazish."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"
