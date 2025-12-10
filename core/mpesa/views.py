from django.http import JsonResponse
from .callbacks import process_callback

def mpesa_callback_view(request):
    if request.method == "POST":
        data = request.json() if hasattr(request, "json") else request.body
        import json
        callback_data = json.loads(request.body)

        result = process_callback(callback_data)
        return JsonResponse(result)

    return JsonResponse({"error": "Invalid method"}, status=405)
