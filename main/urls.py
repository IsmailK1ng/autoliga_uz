from django.urls import path
from django.views.generic import TemplateView
from . import views


urlpatterns = [
    path('', views.index, name='home'),
    path('contact/', views.contact, name='contact'),
    path('products/', views.products, name='products'),
    path('products/<slug:product_id>/', views.product_detail, name='product_detail'),
    path('brand/<slug:slug>/', views.brand_detail, name='brand'),
    path('news/', views.news, name='news'),
    path('news/<slug:slug>/', views.news_detail, name='news_detail'),
    # path('about/', views.about, name='about'),
    # path('become-a-dealer/', views.become_a_dealer, name='become_a_dealer'),
    # path('api/log-js-error/', views.log_js_error, name='log_js_error'),
    path('dealers/', views.dealers, name='dealers'),
    # one name, two forms: reverse('dealer_detail', kwargs={'slug': ...}) or {'pk': ...} (Dealer.get_absolute_url).
    # The id URL of a dealer that has a slug answers 301 to the slug URL (views.dealer_detail).
    path('dealers/<int:pk>/', views.dealer_detail, name='dealer_detail'),
    path('dealers/<slug:slug>/', views.dealer_detail, name='dealer_detail'),
    path('team/', views.team, name='team'),
    path('test-drive/', views.test_drive, name='test_drive'),
    path('privacy/', TemplateView.as_view(template_name='main/privacy.html'), name='privacy'),
    path('terms/', TemplateView.as_view(template_name='main/terms.html'), name='terms'),
]
