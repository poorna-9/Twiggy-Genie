
from django.urls import path

from agent.views import ChatView


urlpatterns = [
    path("", ChatView.as_view(), name="chat"),
]
