#users\serializes.py(Previous)
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class UserSimpleSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="get_role_display")
    profile_image = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id","username","email","first_name","last_name","role","profile_image",]
        
    def get_profile_image(self, obj):
        if obj.profile_image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.profile_image.url)
            return obj.profile_image.url
        return None

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password",
            "first_name",
            "role",
            "profile_image",
        ]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class TeammateSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="get_role_display")

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
        ]

class TeamMemberSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="get_role_display")
    profile_image = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "role",
            "profile_image",
        ]

    def get_profile_image(self, obj):
        # image থাকলে full url পাঠাবে
        if obj.profile_image:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.profile_image.url)
        return None
    
    def get_full_name(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name if name else obj.username

