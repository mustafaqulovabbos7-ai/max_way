from django.urls import path
from . import views

app_name = "food_app"

urlpatterns = [
    path("", views.food_menu_view, name="menu"),
    path("order/", views.order_checkout_view, name="order"),
]