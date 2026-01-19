# your_app/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login,logout
from django.contrib.auth import login
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils import timezone
from datetime import timedelta
import json
from django.core.serializers import serialize
import requests
from .models import User
# your_app/views.py
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.views.generic import TemplateView
from django.urls import reverse_lazy
from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
from .models import GISData
from django.http import HttpResponseForbidden
from django.contrib.gis.geos import GEOSGeometry
from .forms import GISDataUploadForm
from django_ratelimit.decorators import ratelimit
import logging
# Configure logging
logger = logging.getLogger(__name__)
from django.contrib.auth.decorators import user_passes_test
from osgeo import ogr
import os
import os, zipfile, tempfile
import geopandas as gpd
import pandas as pd
from.models import *
import rarfile  # Import rarfile library for .rar support
from django.http import JsonResponse,FileResponse
from django.contrib.gis.geos import GEOSGeometry
from .models import UploadedLayer
from django.contrib.gis.gdal import DataSource
from django.http import HttpResponse
import tempfile
import zipfile
import fiona
import rasterio
from django.views.decorators.csrf import csrf_exempt
# def signup(request):
#     if request.method == 'POST':
#         username = request.POST.get('username')
#         email = request.POST.get('email')
#         password = request.POST.get('password')
#         user_type = request.POST.get('user_type')
#         recaptcha_response = request.POST.get('g-recaptcha-response')

#         # Validate CAPTCHA
#         if not recaptcha_response:
#             messages.error(request, 'Please complete the CAPTCHA.')
#             return render(request, 'signup.html')

#         captcha_verify = requests.post(
#             'https://www.google.com/recaptcha/api/siteverify',
#             data={
#                 'secret': settings.RECAPTCHA_SECRET_KEY,
#                 'response': recaptcha_response
#             }
#         ).json()

#         if not captcha_verify.get('success'):
#             messages.error(request, 'Invalid CAPTCHA. Please try again.')
#             return render(request, 'signup.html')

#         # Validate user type
#         valid_user_types = [choice[0] for choice in User.USER_TYPE_CHOICES]
#         if user_type not in valid_user_types:
#             messages.error(request, 'Invalid user type selected.')
#             return render(request, 'signup.html')

#         # Check for existing username or email
#         if User.objects.filter(username=username).exists():
#             messages.error(request, 'Username already exists.')
#             return render(request, 'signup.html')
#         if User.objects.filter(email=email).exists():
#             messages.error(request, 'Email already exists.')
#             return render(request, 'signup.html')

#         # Create user
#         try:
#             user = User.objects.create_user(
#                 username=username,
#                 email=email,
#                 password=password,  # set_password validates complexity
#                 user_type=user_type,
#                 is_approved=False,
#                 email_verified=False
#             )

#             # Generate verification token
#             user.verification_token = get_random_string(32)
#             user.verification_token_expiry = timezone.now() + timedelta(hours=24)
#             user.save()

#             # Send verification email
#             verification_url = request.build_absolute_uri(
#                 reverse('verify_email', kwargs={'token': user.verification_token})
#             )
#             send_mail(
#                 subject='Verify Your Email - NMCG Web GIS',
#                 message=f'Please click the link to verify your email: {verification_url}\nThis link expires in 24 hours.',
#                 from_email=settings.DEFAULT_FROM_EMAIL,
#                 recipient_list=[email],
#                 fail_silently=False,
#             )

#             messages.success(request, 'Registration successful. Please check your email to verify your account.')
#             return redirect('login')
#         except Exception as e:
#             messages.error(request, f'Error creating user: {str(e)}')
#             return render(request, 'signup.html')

#     return render(request, 'signup.html', {
#         'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY
#     })

def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')  # Still collect email but don't verify
        password = request.POST.get('password')
        user_type = request.POST.get('user_type')
        honeypot = request.POST.get('honeypot')

        # Log form data
        logger.debug(f"Signup attempt: username={username}, email={email}, user_type={user_type}")

        # Honeypot check
        if honeypot:
            logger.warning("Honeypot field filled, possible bot attempt.")
            messages.error(request, 'Invalid form submission.')
            return render(request, 'signup.html')

        # Validate user type
        if user_type not in [choice[0] for choice in User.USER_TYPE_CHOICES]:
            logger.warning(f"Invalid user type: {user_type}")
            messages.error(request, 'Invalid user type.')
            return render(request, 'signup.html')

        # Check existing users
        if User.objects.filter(username=username).exists():
            logger.warning(f"Username already exists: {username}")
            messages.error(request, 'Username already taken.')
            return render(request, 'signup.html')
        if User.objects.filter(email=email).exists():
            logger.warning(f"Email already exists: {email}")
            messages.error(request, 'Email already registered.')
            return render(request, 'signup.html')

        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                user_type=user_type,
                is_approved=False
            )
            logger.info(f"User created: {username}")
            messages.success(request, 'Registration successful. Awaiting admin approval.')
            return redirect('login')
        except Exception as e:
            logger.error(f"Signup failed for {username}: {str(e)}")
            messages.error(request, f'Error: Unable to register - {str(e)}')
            return render(request, 'signup.html')

    return render(request, 'signup.html')

def verify_email(request, token):
    try:
        user = User.objects.get(verification_token=token)
        if user.verification_token_expiry > timezone.now():
            user.email_verified = True
            user.verification_token = None
            user.verification_token_expiry = None
            user.save()
            messages.success(request, 'Email verified. Awaiting admin approval.')
        else:
            messages.error(request, 'Verification link expired.')
    except User.DoesNotExist:
        messages.error(request, 'Invalid verification link.')
    return redirect('login')
# def verify_email(request, token):
#     try:
#         user = User.objects.get(verification_token=token)
#         if user.verification_token_expiry > timezone.now():
#             user.email_verified = True
#             user.verification_token = None
#             user.verification_token_expiry = None
#             user.save()
#             messages.success(request, 'Email verified successfully. Awaiting admin approval.')
#         else:
#             messages.error(request, 'Verification link has expired.')
#     except User.DoesNotExist:
#         messages.error(request, 'Invalid verification link.')
#     return redirect('login')



# def login_view(request):
#     if request.method == 'POST':
#         username = request.POST.get('username')
#         password = request.POST.get('password')
#         user_type = request.POST.get('user_type')

#         # Validate user type
#         valid_user_types = [choice[0] for choice in User.USER_TYPE_CHOICES]
#         if user_type not in valid_user_types:
#             messages.error(request, 'Invalid user type selected.')
#             return render(request, 'login.html')

#         # Authenticate user
#         user = authenticate(request, username=username, password=password)
#         if user is None:
#             messages.error(request, 'Invalid username or password.')
#             return render(request, 'login.html')

#         # Check user type match
#         if user.user_type != user_type:
#             messages.error(request, 'User type does not match.')
#             return render(request, 'login.html')

#         # Check email verification
#         if not user.email_verified:
#             messages.error(request, 'Please verify your email before logging in.')
#             return render(request, 'login.html')

#         # Check approval status
#         if not user.is_approved:
#             messages.error(request, 'Your account is awaiting admin approval.')
#             return render(request, 'login.html')

#         # Check password expiry (e.g., 90 days)
#         if user.last_password_change and (timezone.now() - user.last_password_change).days > 90:
#             messages.error(request, 'Your password has expired. Please reset it.')
#             return redirect('password_reset')

#         # Handle 2FA
#         if user.two_factor_enabled:
#             otp = get_random_string(6, allowed_chars='0123456789')
#             request.session['otp'] = otp
#             request.session['otp_user_id'] = user.id
#             request.session['otp_expiry'] = (timezone.now() + timedelta(minutes=5)).timestamp()
#             send_mail(
#                 subject='Your OTP for Login - NMCG Web GIS',
#                 message=f'Your OTP is {otp}. It is valid for 5 minutes.',
#                 from_email=settings.DEFAULT_FROM_EMAIL,
#                 recipient_list=[user.email],
#                 fail_silently=False,
#             )
#             return redirect('verify_otp')

#         # Log in user
#         login(request, user)
#         request.session['user_id'] = user.id

#         # Role-based redirection
#         if user_type == 'publisher':
#             return redirect(reverse('publisher_dashboard'))
#         elif user_type == 'consumer':
#             return redirect(reverse('consumer_dashboard'))
#         else:  # citizen
#             return redirect(reverse('citizen_dashboard'))

#     return render(request, 'login.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user_type = request.POST.get('user_type')

        # Validate user type
        if user_type not in [choice[0] for choice in User.USER_TYPE_CHOICES]:
            messages.error(request, 'Invalid user type.')
            return render(request, 'login.html')

        # Authenticate
        user = authenticate(request, username=username, password=password)
        if not user:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'login.html')

        # Check user type and approval
        if user.user_type != user_type:
            messages.error(request, 'User type mismatch.')
            return render(request, 'login.html')
        if not user.is_approved:
            messages.error(request, 'Account awaiting admin approval.')
            return render(request, 'login.html')

        # Login and redirect
        login(request, user)
        if user_type == 'publisher':
            return redirect('publisher_dashboard')
        elif user_type == 'consumer':
            return redirect('consumer_dashboard')
        else:
            return redirect('citizen_dashboard')

    return render(request, 'login.html')


def verify_otp(request):
    if request.method == 'POST':
        otp = request.POST.get('otp')
        stored_otp = request.session.get('otp')
        user_id = request.session.get('otp_user_id')
        otp_expiry = request.session.get('otp_expiry')

        if otp_expiry and timezone.now().timestamp() > otp_expiry:
            messages.error(request, 'OTP has expired.')
            return render(request, 'verify_otp.html')

        if otp == stored_otp and user_id:
            user = User.objects.get(id=user_id)
            login(request, user)
            request.session['user_id'] = user.id
            del request.session['otp']
            del request.session['otp_user_id']
            del request.session['otp_expiry']

            # Role-based redirection
            if user.user_type == 'publisher':
                return redirect(reverse('publisher_dashboard'))
            elif user.user_type == 'consumer':
                return redirect(reverse('consumer_dashboard'))
            else:
                return redirect(reverse('citizen_dashboard'))
        else:
            messages.error(request, 'Invalid OTP.')
            return render(request, 'verify_otp.html')

    return render(request, 'verify_otp.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


class CustomPasswordResetView(PasswordResetView):
    template_name = 'password_reset.html'
    email_template_name = 'password_reset_email.html'
    success_url = reverse_lazy('password_reset_done')

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')



def map_views(request):
    if not request.user.is_authenticated or request.user.user_type not in ['publisher', 'consumer']:
        return HttpResponseForbidden('Access denied.')
    
    # Fetch points near a location (e.g., Delhi)
    reference_point = Point(77.23, 28.61, srid=4326)
    points = GISData.objects.annotate(
        distance=Distance('geom', reference_point)
    ).order_by('distance')[:10]
    
    # Serialize points for the template
    points_data = [
        {
            'name': point.name,
            'geom': {'coordinates': [point.geom.x, point.geom.y]}
        } for point in points
    ]
    
    return render(request, 'map.html', {
        'points': points_data,
        'user_type': request.user.user_type
    })

def basic_map_view(request):
    if not request.user.is_authenticated or request.user.user_type != 'citizen':
        return HttpResponseForbidden('Access denied.')
    
    # Fetch only public points
    reference_point = Point(77.23, 28.61, srid=4326)
    points = GISData.objects.filter(attributes__public=True).annotate(
        distance=Distance('geom', reference_point)
    ).order_by('distance')[:5]
    
    points_data = [
        {
            'name': point.name,
            'geom': {'coordinates': [point.geom.x, point.geom.y]}
        } for point in points
    ]
    
    return render(request, 'map.html', {
        'points': points_data,
        'user_type': request.user.user_type
    })

def spatial_analysis(request):
    if not request.user.is_authenticated or request.user.user_type not in ['publisher', 'consumer']:
        return HttpResponseForbidden('Access denied.')
    # Implement spatial analysis logic (e.g., buffer, proximity)
    return render(request, 'spatial_analysis.html')

def download_data(request):
    if not request.user.is_authenticated or request.user.user_type not in ['publisher', 'consumer']:
        return HttpResponseForbidden('Access denied.')
    # Implement data download logic
    return render(request, 'download_data.html')

def publisher_dashboard(request):
    if request.user.user_type != 'publisher':
        return HttpResponseForbidden('Access denied.')
    return render(request, 'publisher_dashboard.html')

def consumer_dashboard(request):
    if request.user.user_type != 'consumer':
        return HttpResponseForbidden('Access denied.')
    return render(request, 'consumer_dashboard.html')

def citizen_dashboard(request):
    if request.user.user_type != 'citizen':
        return HttpResponseForbidden('Access denied.')
    return render(request, 'citizen_dashboard.html')



@ratelimit(key='ip', rate='10/h', method='POST', block=True)
def publish_data(request):
    if not request.user.is_authenticated or request.user.user_type != 'publisher':
        return HttpResponseForbidden('Access denied.')

    if request.method == 'POST':
        form = GISDataUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                gis_data = form.save(commit=False)
                gis_data.created_by = request.user
                if gis_data.vector_file:
                    if gis_data.vector_file.name.endswith('.geojson'):
                        with gis_data.vector_file.open() as f:
                            geojson_data = json.load(f)
                            gis_data.geom = GEOSGeometry(json.dumps(geojson_data['geometry']))
                    elif gis_data.vector_file.name.endswith('.shp'):
                        # Save shapefile temporarily
                        temp_path = os.path.join(settings.MEDIA_ROOT, gis_data.vector_file.name)
                        with open(temp_path, 'wb') as f:
                            for chunk in gis_data.vector_file.chunks():
                                f.write(chunk)
                        # Process shapefile with OGR
                        driver = ogr.GetDriverByName('ESRI Shapefile')
                        data_source = driver.Open(temp_path, 0)
                        layer = data_source.GetLayer()
                        feature = layer.GetNextFeature()
                        geom = feature.GetGeometryRef()
                        gis_data.geom = GEOSGeometry(geom.ExportToWkt())
                        os.remove(temp_path)  # Clean up
                gis_data.save()
                logger.info(f"GIS data uploaded by {request.user.username}: {gis_data.name}")
                messages.success(request, 'Data uploaded successfully. Awaiting admin approval.')
                return redirect('publisher_dashboard')
            except Exception as e:
                logger.error(f"Data upload failed for {request.user.username}: {str(e)}")
                messages.error(request, f'Error: Unable to upload data - {str(e)}')
        else:
            logger.warning(f"Invalid form submission by {request.user.username}")
            messages.error(request, 'Invalid form submission.')
    else:
        form = GISDataUploadForm()

    return render(request, 'publish_data.html', {'form': form})






def is_admin(user):
    return user.is_superuser

@user_passes_test(is_admin)
def approve_data(request):
    if request.method == 'POST':
        data_id = request.POST.get('data_id')
        try:
            gis_data = GISData.objects.get(id=data_id)
            gis_data.approved = True
            gis_data.save()
            logger.info(f"Data approved: {gis_data.name} by {request.user.username}")
            messages.success(request, f"Data '{gis_data.name}' approved.")
        except GISData.DoesNotExist:
            logger.error(f"Data ID {data_id} not found for approval")
            messages.error(request, 'Data not found.')
        return redirect('approve_data')

    pending_data = GISData.objects.filter(approved=False)
    return render(request, 'approve_data.html', {'pending_data': pending_data})


from osgeo import gdal
import shutil
# Configure logging
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

def upload_vector(request):
    if request.method == "POST":
        uploaded_file = request.FILES["file"]
        vector = VectorLayer.objects.create(
            name=uploaded_file.name,
            file_format=uploaded_file.name.split(".")[-1],
            uploaded_file=uploaded_file
        )

        # Extract layers from file
        ds = DataSource(vector.uploaded_file.path)

        for layer in ds:
            SubLayer.objects.create(
                vector_layer=vector,
                name=layer.name,
                geometry_type=layer.geom_type.name,
                srid=layer.srs.srid if layer.srs and layer.srs.srid else 4326,
            )

        return JsonResponse({"status": "success", "vector_id": vector.id})
    return JsonResponse({"status": "error", "message": "Only POST allowed"})


def get_sublayers(request, vector_id):
    sublayers = SubLayer.objects.filter(vector_layer_id=vector_id).values("id", "name", "geometry_type")
    return JsonResponse(list(sublayers), safe=False)

#store layer
def get_geojson(request, sublayer_id):
    sublayer = get_object_or_404(SubLayer, id=sublayer_id)
    vector = sublayer.vector_layer   
    file_path = vector.uploaded_file.path  

    ds = DataSource(file_path)

    # Layer search by name
    if sublayer.name not in [lyr.name for lyr in ds]:
        return JsonResponse({"error": "Layer not found in file"}, status=404)

    layer = ds[sublayer.name]
    features = []
    for feat in layer:
        geom = feat.geom.geojson  
        props = {field: feat.get(field) for field in layer.fields}

        features.append({
            "type": "Feature",
            "geometry": json.loads(geom),
            "properties": props,
        })

    geojson = {
        "type": "FeatureCollection",
        "features": features
    }

    return JsonResponse(geojson)

def map_view(request):
    return render(request, 'map.html')


def download_geojson(request, sublayer_id):
    sublayer = get_object_or_404(SubLayer, id=sublayer_id)
    vector = sublayer.vector_layer
    file_path = vector.uploaded_file.path

    from django.contrib.gis.gdal import DataSource
    ds = DataSource(file_path)

    if sublayer.name not in [lyr.name for lyr in ds]:
        return JsonResponse({"error": "Layer not found in file"}, status=404)

    layer = ds[sublayer.name]

    geojson = {
        "type": "FeatureCollection",
        "features": []
    }

    for feat in layer:
        geom = feat.geom
        geojson["features"].append({
            "type": "Feature",
            "geometry": json.loads(geom.json),
            "properties": feat.fields
        })

    response = HttpResponse(
        json.dumps(geojson),
        content_type="application/geo+json"
    )
    response["Content-Disposition"] = f'attachment; filename="{sublayer.name}.geojson"'
    return response

def download_shapefile(request, sublayer_id):
    sublayer = get_object_or_404(SubLayer, id=sublayer_id)
    vector = sublayer.vector_layer
    file_path = vector.uploaded_file.path

    ds = DataSource(file_path)

    if sublayer.name not in [lyr.name for lyr in ds]:
        return JsonResponse({"error": "Layer not found in file"}, status=404)

    layer = ds[sublayer.name]

    # ✅ Schema (all attributes as string to avoid error)
    schema = {
        "geometry": layer.geom_type.name,
        "properties": {field_name: "str" for field_name in layer.fields}
    }

    # temp dir
    tmpdir = tempfile.mkdtemp()
    shp_path = os.path.join(tmpdir, f"{sublayer.name}.shp")

    # ✅ Write shapefile
    with fiona.open(
        shp_path, mode="w",
        driver="ESRI Shapefile",
        crs=f"EPSG:{sublayer.srid}",
        schema=schema,
        encoding="utf-8"
    ) as shp:
        for feat in layer:
            shp.write({
                "geometry": feat.geom.geojson,
                "properties": {
                    f: (feat.get(f) if feat.get(f) is not None else "")
                    for f in layer.fields
                }
            })

    # ✅ Pack into ZIP
    zip_path = os.path.join(tmpdir, f"{sublayer.name}.zip")
    with zipfile.ZipFile(zip_path, "w") as zf:
        for ext in [".shp", ".shx", ".dbf", ".prj", ".cpg"]:
            f = shp_path.replace(".shp", ext)
            if os.path.exists(f):
                zf.write(f, os.path.basename(f))

    return FileResponse(open(zip_path, "rb"), as_attachment=True, filename=f"{sublayer.name}.zip")


def buffer_geojson(request, sublayer_id):
    distance = float(request.GET.get("distance", 1000))  # default 1000 cm
    download = request.GET.get("download", "false").lower() == "true"

    sublayer = get_object_or_404(SubLayer, id=sublayer_id)
    vector = sublayer.vector_layer
    file_path = vector.uploaded_file.path

    ds = DataSource(file_path)

    if sublayer.name not in [lyr.name for lyr in ds]:
        return JsonResponse({"error": "Layer not found"}, status=404)

    layer = ds[sublayer.name]
    features = []

    for feat in layer:
        geom = GEOSGeometry(feat.geom.wkt, srid=sublayer.srid)
        buffered = geom.buffer(distance)

        props = {field: feat.get(field) for field in layer.fields}

        features.append({
            "type": "Feature",
            "geometry": json.loads(buffered.geojson),
            "properties": props,
        })

    geojson = {"type": "FeatureCollection", "features": features}

    if download:
        response = HttpResponse(json.dumps(geojson), content_type="application/json")
        response['Content-Disposition'] = f'attachment; filename=buffered_{sublayer.name}.geojson'
        return response
    else:
        return JsonResponse(geojson)





def rasterdata(request):
    # Handle file upload
    if request.method == "POST" and request.FILES.get("raster_file"):
        file = request.FILES["raster_file"]

        # Only allow .tif/.tiff
        if not file.name.lower().endswith((".tif", ".tiff")):
            return render(request, "raster_manager.html", {"error": "Only .tif or .tiff files are allowed."})

        name = request.POST.get("name")

        # Read bounds from TIFF
        with rasterio.open(file) as src:
            bounds = src.bounds  # left, bottom, right, top

        RasterLayer.objects.create(
            name=name,
            raster_file=file,
            bounds_west=bounds.left,
            bounds_south=bounds.bottom,
            bounds_east=bounds.right,
            bounds_north=bounds.top
        )

    return render(request, "rasterdata.html")


# Return all rasters for dropdown (AJAX)
def get_rasters(request):
    rasters = RasterLayer.objects.all()
    data = [
        {
            "id": r.id,
            "name": r.name,
            "url": settings.MEDIA_URL + str(r.raster_file),
            "bounds": [r.bounds_west, r.bounds_south, r.bounds_east, r.bounds_north]
        }
        for r in rasters
    ]
    return JsonResponse(data, safe=False)


# Download raster
def download_raster(request, raster_id):
    try:
        raster = RasterLayer.objects.get(id=raster_id)
        filepath = raster.raster_file.path
        return FileResponse(open(filepath, 'rb'), as_attachment=True, filename=os.path.basename(filepath))
    except RasterLayer.DoesNotExist:
        raise HttpResponse("Raster not found")
    
    
    
@csrf_exempt
def clip_raster(request, raster_id):
    try:
        raster = RasterLayer.objects.get(id=raster_id)
        data = json.loads(request.body)
        xmin, ymin, xmax, ymax = data["xmin"], data["ymin"], data["xmax"], data["ymax"]

        src_path = raster.raster_file.path
        clipped_name = f"clipped_{raster.id}.tif"
        clipped_path = os.path.join(settings.MEDIA_ROOT, "raster", clipped_name)

        with rasterio.open(src_path) as src:
            # Ensure bounds are inside raster
            xmin = max(xmin, src.bounds.left)
            xmax = min(xmax, src.bounds.right)
            ymin = max(ymin, src.bounds.bottom)
            ymax = min(ymax, src.bounds.top)

            # Convert bounds to row/col
            row_start, col_start = src.index(xmin, ymax)
            row_stop, col_stop = src.index(xmax, ymin)

            # Ensure indices are valid integers
            row_start, col_start = int(row_start), int(col_start)
            row_stop, col_stop = int(row_stop), int(col_stop)

            window = rasterio.windows.Window.from_slices(
                (row_start, row_stop),
                (col_start, col_stop)
            )

            profile = src.profile
            profile.update({
                "height": int(window.height),
                "width": int(window.width),
                "transform": rasterio.windows.transform(window, src.transform)
            })

            with rasterio.open(clipped_path, "w", **profile) as dst:
                dst.write(src.read(window=window))

        url = settings.MEDIA_URL + "raster/" + clipped_name
        return JsonResponse({"url": url})

    except RasterLayer.DoesNotExist:
        return JsonResponse({"error": "Raster not found"}, status=404)
    except Exception as e:
        # Catch any other errors and return JSON
        return JsonResponse({"error": str(e)}, status=500)  
    

