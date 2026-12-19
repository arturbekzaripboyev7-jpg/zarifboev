from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Category, Post


class CategorySerializer(serializers.ModelSerializer):
    posts_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "posts_count"]


class PostSerializer(serializers.ModelSerializer):
    """Maqola uchun serializer: JSON <-> model."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    owner = serializers.ReadOnlyField(source="owner.username")
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id", "category", "category_name", "title", "body", "likes", "excerpt", "owner",
            "created",
        ]
        read_only_fields = ["likes", "created"]

    def get_excerpt(self, obj):
        """Ro'yxat uchun matnning qisqa bo'lagi."""
        text = obj.body
        return text if len(text) <= 160 else text[:157].rstrip() + "..."

    def validate_title(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Sarlavha kamida 10 ta belgidan iborat bo'lsin.")
        return value.strip()


class UserSerializer(serializers.ModelSerializer):
    """Joriy foydalanuvchi haqida ma'lumot."""

    class Meta:
        model = get_user_model()
        fields = ["id", "username", "is_staff"]


class RegisterSerializer(serializers.ModelSerializer):
    """Ro'yxatdan o'tish: parol faqat yoziladi (write_only), javobda qaytmaydi."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = get_user_model()
        fields = ["id", "username", "password"]

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)
