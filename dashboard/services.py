from food.models import Category, Product, Customer, Order, OrderProduct
import json
from django.db import transaction


def get_categories():
    return Category.objects.order_by('-id')


def get_products():
    return Product.objects.select_related('category').order_by('-id')


def get_customers():
    return Customer.objects.order_by('-id')


def get_orders():
    return (
        Order.objects.select_related('customer')
        .prefetch_related('orderproduct_set__product')
        .order_by('-id')
    )

def get_order_products():
    return OrderProduct.objects.select_related('order', 'product').order_by('-id')



def create_order_from_checkout(
    first_name,
    last_name="",
    phone_number="",
    address="",
    payment_type=1,
    cart_data_raw="",
    status=1,
):
    """Mijoz, buyurtma (Order) va buyurtma mahsulotlarini (OrderProduct) ORM orqali saqlaydi."""
    clean_phone = (phone_number or "").strip()
    clean_first_name = (first_name or "").strip() or "Mijoz"
    clean_last_name = (last_name or "").strip()
    clean_address = (address or "").strip() or "Olib ketish"

    try:
        clean_payment_type = int(payment_type)
    except (ValueError, TypeError):
        clean_payment_type = 1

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
            payment_type=clean_payment_type,
            status=status,
        )

        for item in items:
            if not isinstance(item, dict):
                continue

            product_id = item.get("product_id") or item.get("id")
            try:
                count = int(item.get("count") or item.get("quantity") or 1)
            except (ValueError, TypeError):
                count = 1

            if count <= 0:
                continue

            product = None
            if product_id is not None:
                try:
                    product = Product.objects.filter(pk=int(product_id)).first()
                except (ValueError, TypeError):
                    product = None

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