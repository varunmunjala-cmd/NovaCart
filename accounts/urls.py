from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('become-seller/', views.become_seller, name='become_seller'),
    path('password_reset/',views.forgot_password,name='password_reset')
]