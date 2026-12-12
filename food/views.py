from django.contrib import messages
from django.shortcuts import render

from .forms import OrderCheckoutForm
from .sevices import fetch_all_foods, create_order_record


def food_menu_view(request):
    foods = fetch_all_foods()
    return render(request, "food/index.html", {"foods": foods})


def order_checkout_view(request):
    order_id = None
    foods = fetch_all_foods()
    total_price = 0

    if request.method == "POST":
        form = OrderCheckoutForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            total_price = data.get("total_price") or 0

            order_id = create_order_record(
                customer_name=data["customer_name"],
                customer_phone=data["customer_phone"],
                delivery_type=data["delivery_type"],
                address=data.get("customer_address", ""),
                comment=data.get("comment", ""),
                payment_method=data["payment_method"],
                total_price=total_price,
                cart_data_raw=data.get("cart_data", ""),
            )
            messages.success(
                request,
                f"Buyurtmangiz qabul qilindi! Buyurtma raqami: #{order_id}"
                if order_id
                else "Buyurtmangiz qabul qilindi!",
            )
            form = OrderCheckoutForm()
            total_price = 0
        else:
            total_price = form.data.get("total_price") or 0
            messages.error(request, "Ma'lumotlarni tekshirib, qaytadan kiriting.")
    else:
        form = OrderCheckoutForm()

    return render(
        request,
        "food/order.html",
        {
            "form": form,
            "order_id": order_id,
            "foods": foods,
            "total_price": total_price,
        },
    )


