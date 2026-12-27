from django.shortcuts import render

import uuid
import logging

from asgiref.sync import async_to_sync

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions

from agent.serializers import ChatRequestSerializer
from agent.graph import run_agent


logger = logging.getLogger(__name__)


class ChatView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):

        serializer = ChatRequestSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        message = serializer.validated_data["message"]

        conversation_id = serializer.validated_data.get(
            "conversation_id",
            str(uuid.uuid4()),
        )

        # Get the original access token from the request.
        authorization = request.headers.get(
            "Authorization",
            "",
        )

        if not authorization.startswith("Bearer "):
            return Response(
                {"error": "Bearer token required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user_token = authorization.split(" ", 1)[1]

        try:

            reply = async_to_sync(run_agent)(
                message=message,
                conversation_id=conversation_id,
                user_id=str(request.user.id),
                user_token=user_token,
            )

            return Response(
                {
                    "conversation_id": conversation_id,
                    "reply": reply,
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            logger.exception("Twiggy Genie agent request failed.")

            return Response(
                {
                    "error": (
                        "Sorry, the assistant is temporarily "
                        "unable to process your request."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
