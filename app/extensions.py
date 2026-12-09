"""Flask extensions initialized by the application factory."""

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from flask_wtf.csrf import CSRFProtect
from prometheus_flask_exporter import PrometheusMetrics

csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)
talisman = Talisman()
metrics = PrometheusMetrics.for_app_factory(path="/metrics", export_defaults=True)
