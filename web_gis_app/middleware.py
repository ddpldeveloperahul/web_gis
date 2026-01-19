# your_app/middleware.py
from django.http import HttpResponseForbidden

class RoleBasedAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            user_type = request.user.user_type
            path = request.path

            publisher_paths = ['/publisher_dashboard/', '/publish_data/', '/publish_api/']
            consumer_paths = ['/consumer_dashboard/', '/full_map_browsing/']
            citizen_paths = ['/citizen_dashboard/', '/basic_map_browsing/']

            if user_type == 'publisher' and path not in publisher_paths:
                return HttpResponseForbidden('Access denied for Publishers.')
            elif user_type == 'consumer' and path not in consumer_paths:
                return HttpResponseForbidden('Access denied for Consumers.')
            elif user_type == 'citizen' and path not in citizen_paths:
                return HttpResponseForbidden('Access denied for Citizens.')

        return self.get_response(request)