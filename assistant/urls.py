from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.chat, name='assistant_chat'),
    path('', views.assistant_page, name='assistant_page'),
]