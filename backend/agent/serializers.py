
from rest_framework import serializers


class ChatRequestSerializer(serializers.Serializer):

    message = serializers.CharField(
        required=True,
        max_length=3000,
        trim_whitespace=True,
    )

    conversation_id = serializers.CharField(
        required=False,
        max_length=100,
        allow_blank=False,
    )
