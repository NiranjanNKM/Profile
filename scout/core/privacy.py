from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers

def protect(get_response):
    def middleware(request):
        if request.method=='POST' and (not request.META.get('CONTENT_LENGTH','').isdigit() or int(request.META['CONTENT_LENGTH'])>6*1024**2):
            response=HttpResponse('Request too large.',status=413)
        else:
            response=get_response(request)
        add_never_cache_headers(response)
        response['Content-Security-Policy']="default-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
        response['Permissions-Policy']='camera=(), microphone=(), geolocation=(), payment=()'
        response['X-Robots-Tag']='noindex, nofollow'
        return response
    return middleware
