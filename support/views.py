from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import SupportTicket
from .forms import SupportTicketForm, TicketReplyForm, TicketReply
from django.contrib.auth.decorators import login_required, user_passes_test

def is_staff_user(user):
    return user.is_staff

@login_required
def raise_ticket(request):
    if request.method == 'POST':
        form = SupportTicketForm(request.POST, user=request.user)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.user = request.user
            ticket.save()
            return redirect('ticket_detail', ticket_id=ticket.id)
    else:
        form = SupportTicketForm(user=request.user)

    return render(request, 'support/raise_ticket.html', {'form': form})


@login_required
def my_tickets(request):
    tickets = SupportTicket.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'support/my_tickets.html', {'tickets': tickets})


@login_required
def ticket_detail(request, ticket_id):
    ticket = get_object_or_404(SupportTicket, id=ticket_id, user=request.user)

    if request.method == 'POST':
        form = TicketReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.user = request.user
            reply.is_staff_reply = False
            reply.save()
            return redirect('ticket_detail', ticket_id=ticket.id)
    else:
        form = TicketReplyForm()

    return render(request, 'support/ticket_detail.html', {'ticket': ticket, 'form': form})


@login_required
@user_passes_test(is_staff_user)
def support_dashboard(request):
    tickets = SupportTicket.objects.all().order_by('-created_at')
    return render(request, 'support/support_dashboard.html', {'tickets': tickets})


@login_required
@user_passes_test(is_staff_user)
def staff_ticket_reply(request, ticket_id):
    ticket = get_object_or_404(SupportTicket, id=ticket_id)

    if request.method == 'POST':
        message = request.POST.get('message')
        new_status = request.POST.get('status')

        if message:
            TicketReply.objects.create(ticket=ticket, user=request.user, message=message, is_staff_reply=True)
        if new_status:
            ticket.status = new_status
            ticket.save()

        return redirect('staff_ticket_reply', ticket_id=ticket.id)

    return render(request, 'support/staff_ticket_reply.html', {'ticket': ticket})