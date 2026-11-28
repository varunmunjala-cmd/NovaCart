from django.urls import path
from . import views

urlpatterns = [
    path('raise/', views.raise_ticket, name='raise_ticket'),
    path('my-tickets/', views.my_tickets, name='my_tickets'),
    path('ticket/<int:ticket_id>/', views.ticket_detail, name='ticket_detail'),
    path('dashboard/', views.support_dashboard, name='support_dashboard'),
    path('dashboard/ticket/<int:ticket_id>/', views.staff_ticket_reply, name='staff_ticket_reply'),
]