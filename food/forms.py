import re
from django import forms


class OrderCheckoutForm(forms.Form):
    DELIVERY_CHOICES = [
        ("delivery", "Yetkazib berish"),
        ("pickup", "Olib ketish"),
    ]
    PAYMENT_CHOICES = [
        ("cash", "Naqd pul"),
        ("card", "Karta orqali"),
    ]

    customer_name = forms.CharField(
        max_length=120,
        error_messages={"required": "Ismingizni kiriting."},
    )
    customer_phone = forms.CharField(
        max_length=30,
        error_messages={"required": "Telefon raqamingizni kiriting."},
    )
    delivery_type = forms.ChoiceField(choices=DELIVERY_CHOICES)
    customer_address = forms.CharField(max_length=255, required=False)
    comment = forms.CharField(widget=forms.Textarea, required=False)
    payment_method = forms.ChoiceField(choices=PAYMENT_CHOICES)
    cart_data = forms.CharField(required=False)
    total_price = forms.IntegerField(min_value=0, required=False)

    def clean_customer_name(self):
        name = (self.cleaned_data.get("customer_name") or "").strip()
        if not name:
            raise forms.ValidationError("Ismingizni kiriting.")
        return name

    def clean_customer_phone(self):
        phone = (self.cleaned_data.get("customer_phone") or "").strip()
        digits = re.sub(r"\D", "", phone)
        if len(digits) < 9:
            raise forms.ValidationError("To‘g‘ri telefon raqam kiriting.")
        return phone

    def clean_total_price(self):
        price = self.cleaned_data.get("total_price")
        if price is None or price < 0:
            return 0
        return price

    def clean(self):
        cleaned_data = super().clean()
        delivery_type = cleaned_data.get("delivery_type")
        address = (cleaned_data.get("customer_address") or "").strip()

        if delivery_type == "delivery" and not address:
            self.add_error("customer_address", "Yetkazib berish uchun manzilni kiriting.")

        cleaned_data["customer_address"] = address
        return cleaned_data