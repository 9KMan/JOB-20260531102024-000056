from collections import defaultdict
import threading
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

_metrics = defaultdict(int)
_metrics_lock = threading.Lock()


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        key = f"{request.method}:{request.url.path}:{response.status_code}"
        with _metrics_lock:
            _metrics[key] += 1
        
        return response


def get_metrics() -> dict:
    with _metrics_lock:
        return dict(_metrics)