from django.contrib import admin
from .models import SupportTicket, TicketReply


class TicketReplyInline(admin.TabularInline):
    model = TicketReply
    extra = 1
    readonly_fields = ('created_at',)


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'subject', 'user', 'category', 'status', 'created_by_ai', 'created_at')
    list_filter = ('status', 'category', 'created_by_ai')
    search_fields = ('subject', 'user__username')
    inlines = [TicketReplyInline]
