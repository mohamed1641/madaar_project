from rest_framework.response import Response

def ok(data=None, status=200):
    return Response(data or {"ok": True}, status=status)

def err(code: str, message: str, status=400, **details):
    payload = {"error": {"code": code, "message": message}}
    if details:
        payload["error"]["details"] = details
    return Response(payload, status=status)
