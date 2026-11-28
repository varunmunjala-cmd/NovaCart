from django import forms
from .models import ReturnRequest
from accounts.models import BankAccount


class ReturnReasonForm(forms.Form):
    quantity = forms.IntegerField(
        min_value=1,
        label="How Many units Are You returning?"
    )
    reason = forms.ChoiceField(
        choices=ReturnRequest.REASON_CHOICES,
        widget=forms.RadioSelect,
        label="Why are you returning this item?"
    )


class ReturnTypeForm(forms.Form):
    return_type = forms.ChoiceField(
        choices=ReturnRequest.TYPE_CHOICES,
        widget=forms.RadioSelect,
        label="What would you like to do?"
    )


class ExchangeForm(forms.Form):
    exchange_note = forms.CharField(
        widget=forms.Textarea(attrs={'placeholder': 'e.g. Exchange size M for size L'}),
        label="What would you like to change?"
    )


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ['account_holder_name', 'account_number', 'ifsc_code', 'bank_name']



class CancelReturnForm(forms.Form):
    cancel_reason = forms.ChoiceField(
        choices=ReturnRequest.CANCEL_REASON_CHOICES,
        widget=forms.RadioSelect,
        label="Select a reason for cancelling this return"
    )