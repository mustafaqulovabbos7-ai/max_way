import json
from django.db import transaction

from .models import Customer, Order, OrderProduct, Product


def fetch_all_foods():
    """Bazadan barcha mahsulotlarni qaytaradi."""
    return list(Product.objects.all().order_by("-id"))


def parse_cart_items(cart_data_raw):
    """Savat JSON satrini xavfsiz ro'yxatga o'tkazadi."""
    if not cart_data_raw:
        return []
    try:
        parsed = json.loads(cart_data_raw)
        if isinstance(parsed, list):
            return parsed
    except (ValueError, TypeError):
        pass
    return []


def calculate_cart_total(items, fallback_total=0):
    """Mahsulotlar ro'yxatidan umumiy summani hisoblaydi."""
    calculated = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            price = int(item.get("price") or 0)
            count = int(item.get("count") or item.get("quantity") or 1)
            if price > 0 and count > 0:
                calculated += price * count
        except (ValueError, TypeError):
            continue

    if calculated > 0:
        return calculated
    try:
        return max(0, int(fallback_total or 0))
    except (ValueError, TypeError):
        return 0


def create_order_record(
    customer_name,
    customer_phone,
    delivery_type,
    address="",
    comment="",
    payment_method="cash",
    total_price=0,
    cart_data_raw="",
):
    """Buyurtmani Customer, Order va OrderProduct modellariga saqlaydi."""
    items = parse_cart_items(cart_data_raw)
    _ = calculate_cart_total(items, fallback_total=total_price)

    payment_map = {"cash": 1, "card": 2}
    payment_type = payment_map.get(payment_method, 1)

    name_parts = (customer_name or "").strip().split(" ", 1)
    first_name = name_parts[0] if name_parts and name_parts[0] else "Mijoz"
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    final_address = address.strip() if delivery_type == "delivery" else "Olib ketish"

    with transaction.atomic():
        customer, created = Customer.objects.get_or_create(
            phone_number=customer_phone,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
            },
        )
        if not created:
            customer.first_name = first_name
            if last_name:
                customer.last_name = last_name
            customer.save(update_fields=["first_name", "last_name"])

        order = Order.objects.create(
            payment_type=payment_type,
            status=1,
            address=final_address,
            customer=customer,
        )

        for item in items:
            if not isinstance(item, dict):
                continue
            title = (item.get("title") or item.get("name") or "").strip()
            raw_qty = item.get("qty") if item.get("qty") is not None else (
                item.get("count") if item.get("count") is not None else item.get("quantity")
            )
            try:
                count = int(raw_qty if raw_qty is not None else 1)
            except (ValueError, TypeError):
                count = 1

            try:
                price = int(item.get("price") or 0)
            except (ValueError, TypeError):
                price = 0

            if not title or count <= 0:
                continue

            product = None
            raw_id = item.get("id") or item.get("product_id")
            if raw_id:
                try:
                    product = Product.objects.filter(pk=int(raw_id)).first()
                except (ValueError, TypeError):
                    product = None

            if not product:
                product = Product.objects.filter(title__iexact=title).first()

            OrderProduct.objects.create(
                order=order,
                product=product,
                count=count,
                price=price,
            )
