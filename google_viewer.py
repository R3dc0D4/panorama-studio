"""Google Maps URL recognition and browser handoff (no API or scraping)."""
import re
from urllib.parse import parse_qs, urlparse


def provider_for_url(value):
    """Classify a user-supplied URL without making any network calls."""
    parsed = urlparse(value.strip())
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.hostname or "").lower()
    if host in {"maps.app.goo.gl", "goo.gl"} and parsed.path.startswith("/maps"):
        return "google"
    if host == "maps.app.goo.gl":
        return "google"
    if host in {"google.com", "www.google.com", "maps.google.com", "google.com.tr", "www.google.com.tr"} and (
        parsed.path.startswith("/maps") or host == "maps.google.com"
    ):
        return "google"
    if host in {"yandex.ru", "yandex.com", "yandex.com.tr", "yandex.kz", "yandex.maps"} or host.endswith((".yandex.ru", ".yandex.com", ".yandex.com.tr", ".yandex.kz")):
        return "yandex"
    return None


def google_coordinates(value):
    """Extract Google Maps lat/lon from common Street View and map URL forms."""
    if provider_for_url(value) != "google":
        raise ValueError("Geçerli bir Google Maps bağlantısı girin")
    parsed = urlparse(value.strip())
    match = re.search(r"/@(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", parsed.path)
    if match:
        lat, lon = map(float, match.groups())
    else:
        params = parse_qs(parsed.query)
        candidate = (params.get("viewpoint") or params.get("cbll") or params.get("ll") or [None])[0]
        if not candidate:
            raise ValueError("Bağlantı konum içermiyor. Google Maps'te Street View'u açıp adres çubuğundaki tam bağlantıyı kopyalayın.")
        try:
            lat, lon = (float(x) for x in candidate.split(",", 1))
        except (ValueError, AttributeError) as exc:
            raise ValueError("Google bağlantısındaki koordinatlar okunamadı") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Geçersiz koordinatlar")
    return lat, lon
