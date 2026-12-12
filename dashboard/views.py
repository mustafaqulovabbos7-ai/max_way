import json
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from food.forms import OrderCheckoutForm
from food.models import Category, Customer, Order, OrderProduct, Product
from . import services
from .forms import (
    CategoryForm,
    CustomerForm,
    OrderForm,
    OrderProductForm,
    ProductForm,
)


def login_required_decorator(func):
    return login_required(func, login_url="login_page")


def _record_action(request, message, counter_key=None):
    actions = request.session.get("actions", [])
    actions.append(message)
    request.session["actions"] = actions

    if counter_key:
        count = request.session.get(counter_key, 0) + 1
        request.session[counter_key] = count


def _split_customer_name(full_name):
    parts = [part for part in (full_name or "").strip().split() if part]
    if not parts:
        return "Mijoz", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def _map_payment_type(payment_method):
    mapping = {
        "cash": 1,
        "card": 2,
    }
    return mapping.get(str(payment_method).lower(), 1)


def _create_dashboard_order(
    first_name,
    last_name="",
    phone_number="",
    address="",
    payment_type=1,
    cart_data_raw="",
    status=1,
):
    clean_phone = (phone_number or "").strip()
    clean_first_name = (first_name or "").strip() or "Mijoz"
    clean_last_name = (last_name or "").strip()
    clean_address = (address or "").strip() or "Olib ketish"

    items = []
    if cart_data_raw:
        try:
            parsed = json.loads(cart_data_raw)
            if isinstance(parsed, list):
                items = parsed
        except (ValueError, TypeError):
            items = []

    with transaction.atomic():
        customer, created = Customer.objects.get_or_create(
            phone_number=clean_phone,
            defaults={
                "first_name": clean_first_name,
                "last_name": clean_last_name,
            },
        )
        if not created:
            updated = False
            if clean_first_name and customer.first_name != clean_first_name:
                customer.first_name = clean_first_name
                updated = True
            if clean_last_name and customer.last_name != clean_last_name:
                customer.last_name = clean_last_name
                updated = True
            if updated:
                customer.save(update_fields=["first_name", "last_name"])

        order = Order.objects.create(
            customer=customer,
            address=clean_address,
            payment_type=payment_type,
            status=status,
        )

        for item in items:
            if not isinstance(item, dict):
                continue

            product_id = item.get("product_id") or item.get("id")
            raw_qty = (
                item.get("qty")
                if item.get("qty") is not None
                else (
                    item.get("count")
                    if item.get("count") is not None
                    else item.get("quantity")
                )
            )
            try:
                count = int(raw_qty if raw_qty is not None else 1)
            except (ValueError, TypeError):
                count = 1

            if count <= 0:
                continue

            product = None
            if product_id is not None and str(product_id).strip() != "":
                try:
                    product = Product.objects.filter(pk=int(product_id)).first()
                except (ValueError, TypeError):
                    product = None

            if not product:
                title = (item.get("title") or item.get("name") or "").strip()
                if title:
                    product = Product.objects.filter(title__iexact=title).first()

            try:
                price = int(item.get("price") or (product.price if product else 0) or 0)
            except (ValueError, TypeError):
                price = product.price if product else 0

            OrderProduct.objects.create(
                order=order,
                product=product,
                count=count,
                price=price,
            )

        return order


# FRONTEND (MENU & ORDER CHECKOUT)
def food_menu_view(request):
    products = services.get_products()
    categories = services.get_categories()
    return render(
        request,
        "food/index.html",
        {
            "foods": products,
            "products": products,
            "categories": categories,
        },
    )


def order_checkout_view(request):
    order_id = None
    products = services.get_products()
    total_price = 0

    if request.method == "POST":
        form = OrderCheckoutForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            first_name, last_name = _split_customer_name(data["customer_name"])
            payment_type = _map_payment_type(data["payment_method"])
            address = data.get("customer_address", "")

            if data["delivery_type"] == "pickup" and not address:
                address = "Olib ketish"

            order = _create_dashboard_order(
                first_name=first_name,
                last_name=last_name,
                phone_number=data["customer_phone"],
                address=address,
                payment_type=payment_type,
                cart_data_raw=data.get("cart_data", ""),
                status=1,
            )
            order_id = order.pk if order else None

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
            "foods": products,
            "total_price": total_price,
        },
    )


# AUTH
@login_required_decorator
def logout_page(request):
    logout(request)
    return redirect("login_page")


def login_page(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("home_page")

    return render(request, "login.html")


# DASHBOARD HOME
@login_required_decorator
def home_page(request):
    categories = services.get_categories()
    products = services.get_products()
    customers = services.get_customers()
    orders = services.get_orders()
    order_products = services.get_order_products()

    ctx = {
        "counts": {
            "categories": categories.count(),
            "products": products.count(),
            "customers": customers.count(),
            "orders": orders.count(),
            "order_products": order_products.count(),
            "new_orders": orders.filter(status=1).count(),
        },
        "latest_orders": orders[:10],
        "latest_customers": customers[:5],
    }
    return render(request, "adminapp2/index.html", ctx)


# CATEGORY
@login_required_decorator
def category_list(request):
    categories = Category.objects.all().order_by("-id")
    return render(request, "category/list.html", {"categories": categories})


@login_required_decorator
def category_create(request):
    model = Category()
    form = CategoryForm(request.POST or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Yangi kategoriya yaratildi: {obj.title}", "category_count")
        return redirect("category_list")
    return render(request, "category/form.html", {"model": model, "form": form})


@login_required_decorator
def category_edit(request, pk):
    model = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Kategoriya tahrirlandi: {obj.title}")
        return redirect("category_list")
    return render(request, "category/form.html", {"model": model, "form": form})


@login_required_decorator
def category_delete(request, pk):
    model = get_object_or_404(Category, pk=pk)
    title = getattr(model, "title", f"#{pk}")
    model.delete()
    _record_action(request, f"Kategoriya o'chirildi: {title}")
    return redirect("category_list")


@login_required_decorator
def product_list(request):
    products = Product.objects.all().order_by("-id")
    return render(request, "product/list.html", {"products": products})


@login_required_decorator
def product_create(request):
    model = Product()
    form = ProductForm(request.POST or None, request.FILES or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Yangi mahsulot qo'shildi: {obj.title}", "product_count")
        return redirect("product_list")
    return render(request, "product/form.html", {"model": model, "form": form})


@login_required_decorator
def product_edit(request, pk):
    model = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Mahsulot tahrirlandi: {obj.title}")
        return redirect("product_list")
    return render(request, "product/form.html", {"model": model, "form": form})


@login_required_decorator
def product_delete(request, pk):
    model = get_object_or_404(Product, pk=pk)
    title = getattr(model, "title", f"#{pk}")
    model.delete()
    _record_action(request, f"Mahsulot o'chirildi: {title}")
    return redirect("product_list")


# CUSTOMER
@login_required_decorator
def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        label = getattr(obj, "full_name", None) or getattr(obj, "name", None) or f"#{obj.pk}"
        _record_action(request, f"Yangi mijoz qo'shildi: {label}", "customer_count")
        return redirect("customer_list")
    return render(request, "customer/form.html", {"form": form})


@login_required_decorator
def customer_edit(request, pk):
    model = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        label = getattr(obj, "full_name", None) or getattr(obj, "name", None) or f"#{obj.pk}"
        _record_action(request, f"Mijoz ma'lumotlari tahrirlandi: {label}")
        return redirect("customer_list")
    return render(request, "customer/form.html", {"model": model, "form": form})


@login_required_decorator
def customer_delete(request, pk):
    model = get_object_or_404(Customer, pk=pk)
    label = getattr(model, "full_name", None) or getattr(object, "name", None) or f"#{pk}"
    model.delete()
    _record_action(request, f"Mijoz o'chirildi: {label}")
    return redirect("customer_list")


@login_required_decorator
def customer_list(request):
    return render(request, "customer/list.html", {"customers": services.get_customers()})


# ORDER
@login_required_decorator
def order_create(request):
    form = OrderForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Yangi buyurtma yaratildi: #{obj.pk}", "order_count")
        return redirect("order_list")
    return render(request, "order/form.html", {"form": form})


@login_required_decorator
def order_edit(request, pk):
    model = get_object_or_404(Order, pk=pk)
    form = OrderForm(request.POST or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Buyurtma tahrirlandi: #{obj.pk}")
        return redirect("order_list")
    return render(request, "order/form.html", {"model": model, "form": form})


@login_required_decorator
def order_delete(request, pk):
    model = get_object_or_404(Order, pk=pk)
    model.delete()
    _record_action(request, f"Buyurtma o'chirildi: #{pk}")
    return redirect("order_list")


@login_required_decorator
def order_list(request):
    return render(request, "order/list.html", {"orders": services.get_orders()})


# ORDER PRODUCT
@login_required_decorator
def order_product_create(request):
    form = OrderProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Buyurtmaga mahsulot qo'shildi: #{obj.pk}")
        return redirect("order_product_list")
    return render(request, "order_product/form.html", {"form": form})


@login_required_decorator
def order_product_edit(request, pk):
    model = get_object_or_404(OrderProduct, pk=pk)
    form = OrderProductForm(request.POST or None, instance=model)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        _record_action(request, f"Buyurtma mahsuloti tahrirlandi: #{obj.pk}")
        return redirect("order_product_list")
    return render(request, "order_product/form.html", {"model": model, "form": form})


@login_required_decorator
def order_product_delete(request, pk):
    model = get_object_or_404(OrderProduct, pk=pk)
    model.delete()
    _record_action(request, f"Buyurtma mahsuloti o'chirildi: #{pk}")
    return redirect("order_product_list")


@login_required_decorator
def order_product_list(request):
    return render(request, "order_product/list.html", {"order_products": services.get_order_products()})


# PROFILE
@login_required_decorator
def profile(request):
    ctx = {
        "actions": request.session.get("actions", []),
        "counts": {
            "categories": request.session.get("category_count", 0),
            "products": request.session.get("product_count", 0),
            "orders": request.session.get("order_count", 0),
        },
    }
    return render(request, "profile.html", ctx)