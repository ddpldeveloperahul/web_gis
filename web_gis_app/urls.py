from django.urls import path
from django.views.generic import TemplateView
from.import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('verify-email/<str:token>/', views.verify_email, name='verify_email'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('password_reset/', views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', TemplateView.as_view(template_name='password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', TemplateView.as_view(template_name='password_reset_complete.html'), name='password_reset_complete'),
    
    
    path('map/', views.map_view, name='map_view'),
    path('basic_map/', views.basic_map_view, name='basic_map_view'),
    path('spatial_analysis/', views.spatial_analysis, name='spatial_analysis'),
    path('download_data/', views.download_data, name='download_data'),
    path('publisher_dashboard/', views.publisher_dashboard, name='publisher_dashboard'),
    path('consumer_dashboard/', views.consumer_dashboard, name='consumer_dashboard'),
    path('citizen_dashboard/', views.citizen_dashboard, name='citizen_dashboard'),
    path('publish_data/', views.publish_data, name='publish_data'),
    path('approve_data/', views.approve_data, name='approve_data'),
    
    path('upload-vector/', views.upload_vector, name="upload_vector"),
    path('get-sublayers/<int:vector_id>/', views.get_sublayers, name="get_sublayers"),
    path('get-geojson/<int:sublayer_id>/', views.get_geojson, name="get_geojson"),
    path("download-shapefile/<int:sublayer_id>/", views.download_shapefile, name="download_shapefile"),

    path("download-geojson/<int:sublayer_id>/", views.download_geojson, name="download_geojson"),
    
   
    path("buffer-geojson/<int:sublayer_id>/", views.buffer_geojson, name="buffer_geojson"),
    path("rasterdata/", views.rasterdata, name="rasterdata"),
    path("rasters/", views.get_rasters, name="get_rasters"),
    path("download/<int:raster_id>/", views.download_raster, name="download_raster"),
    path("clip/<int:raster_id>/", views.clip_raster, name="clip_raster"),

    # Add dashboard URLs
    # path('publisher_dashboard/', views.publisher_dashboard, name='publisher_dashboard'),
    # path('consumer_dashboard/', views.consumer_dashboard, name='consumer_dashboard'),
    # path('citizen_dashboard/', views.citizen_dashboard, name='citizen_dashboard'),

]    