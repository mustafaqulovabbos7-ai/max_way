from django.urls import path
from .views import *

urlpatterns = [
    path('', home_page, name='home_page'),
    path('login_page/', login_page, name='login_page'),
    path('logout_page/', logout_page, name='logout_page'),

    path('menu/', food_menu_view, name='menu'),
    path('checkout/', order_checkout_view, name='order'),

    path('category/create/', category_create, name='category_create'),
    path('category/<int:pk>/edit/', category_edit, name='category_edit'),
    path('category/<int:pk>/delete/', category_delete, name='category_delete'),
    path('category/list/', category_list, name='category_list'),

    path('product/create/', product_create, name='product_create'),
    path('product/<int:pk>/edit/', product_edit, name='product_edit'),
    path('product/<int:pk>/delete/', product_delete, name='product_delete'),
    path('product/list/', product_list, name='product_list'),

    path('customer/create/', customer_create, name='customer_create'),
    path('customer/<int:pk>/edit/', customer_edit, name='customer_edit'),
    path('customer/<int:pk>/delete/', customer_delete, name='customer_delete'),
    path('customer/list/', customer_list, name='customer_list'),

    path('order/create/', order_create, name='order_create'),
    path('order/<int:pk>/edit/', order_edit, name='order_edit'),
    path('order/<int:pk>/delete/', order_delete, name='order_delete'),
    path('order/list/', order_list, name='order_list'),

    path('order-product/create/', order_product_create, name='order_product_create'),
    path('order-product/<int:pk>/edit/', order_product_edit, name='order_product_edit'),
    path('order-product/<int:pk>/delete/', order_product_delete, name='order_product_delete'),
    path('order-product/list/', order_product_list, name='order_product_list'),

    path('profile/', profile, name='profile'),
]