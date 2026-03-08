from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'college_id', 'role']
        read_only_fields = ['id', 'role']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            college_id=validated_data['college_id'],
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """Read-only serializer for user profile."""

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'college_id','role']
        read_only_fields = fields
