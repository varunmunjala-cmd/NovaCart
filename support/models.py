from django.db import models
from django.contrib.auth.models import User
from orders.models import Order


class SupportTicket(models.Model):
    CATEGORY_CHOICES = (
        ('order_issue', 'Order Issue'),
        ('return_refund', 'Return / Refund'),
        ('account', 'Account Help'),
        ('payment', 'Payment Issue'),
        ('other', 'Other'),
    )
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_tickets')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets')

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')

    # Marks tickets created automatically by the AI assistant, so we can show that in the UI
    created_by_ai = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def _str_(self):
        return f"#{self.id} - {self.subject} ({self.get_status_display()})"


class TicketReply(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='replies')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()

    # Distinguishes a reply from the customer vs. from support staff, for styling in the template
    is_staff_reply = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        return f"Reply on Ticket #{self.ticket.id}"