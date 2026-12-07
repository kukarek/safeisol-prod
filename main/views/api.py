from django.core.cache import cache
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import AnonRateThrottle
from ..models import Product, TrackerEvent
from ..serializers import ProductSerializer, ContactRequestSerializer
import logging
import threading
import urllib.request
import json
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger('django')

# --- Геолокация по IP -------------------------------------------------------
# ВАЖНО: ip-api.com недоступен с продакшн-сервера (таймаут), поэтому вызов
# внешнего API НИКОГДА не должен выполняться в обработчике запроса: раньше
# каждый POST /api/track/ висел 3 секунды и блокировал единственный
# gunicorn-воркер, из-за чего страницы открывались по 4-8 секунд.
# Теперь геоданные добираются асинхронно в фоновом пуле потоков.
_GEO_TTL_OK = 60 * 60 * 24 * 7      # успешный результат — на неделю
_GEO_TTL_FAIL = 60 * 60 * 2         # ошибку помним 2 часа, чтобы не долбить API
_GEO_TIMEOUT = 2                    # секунд, только внутри фонового потока
_GEO_MAX_WORKERS = 1                # крошечный пул: апстрим всё равно недоступен

_geo_pool = ThreadPoolExecutor(max_workers=_GEO_MAX_WORKERS, thread_name_prefix='geo')
_geo_inflight: set[str] = set()
_geo_lock = threading.Lock()


def _geo_lookup_blocking(ip: str) -> dict:
    """Синхронный запрос к ip-api.com. Вызывать ТОЛЬКО из фонового потока."""
    try:
        url = (
            f'http://ip-api.com/json/{ip}'
            '?fields=status,country,countryCode,regionName,city,lat,lon,timezone'
        )
        req = urllib.request.Request(url, headers={'User-Agent': 'SAFEISOL-Tracker/1.0'})
        with urllib.request.urlopen(req, timeout=_GEO_TIMEOUT) as resp:
            data = json.loads(resp.read().decode())
            if data.get('status') == 'success':
                return {
                    'country': data.get('country', ''),
                    'country_code': data.get('countryCode', ''),
                    'city': data.get('city', ''),
                    'region': data.get('regionName', ''),
                    'latitude': data.get('lat'),
                    'longitude': data.get('lon'),
                    'timezone': data.get('timezone', ''),
                }
    except Exception as e:  # недоступность API — не ошибка приложения
        logger.debug(f"Geo lookup failed for {ip}: {e}")
    return {}


def _enrich_event(event_id: int, ip: str) -> None:
    """Фоновая задача: получить гео и дописать его в metadata события."""
    from django.db import connection

    try:
        geo = _geo_lookup_blocking(ip)
        cache.set(
            f'geo:{ip}',
            geo or None,
            _GEO_TTL_OK if geo else _GEO_TTL_FAIL,
        )
        if not geo:
            return
        event = TrackerEvent.objects.filter(pk=event_id).only('metadata').first()
        if event is None:
            return
        metadata = event.metadata or {}
        metadata['geo'] = geo
        TrackerEvent.objects.filter(pk=event_id).update(metadata=metadata)
    except Exception as e:
        logger.debug(f"Geo enrichment failed for event {event_id}: {e}")
    finally:
        # У потоков пула своё соединение с БД — закрываем, чтобы не копились.
        try:
            connection.close()
        except Exception:
            pass
        with _geo_lock:
            _geo_inflight.discard(ip)


def resolve_geo(ip):
    """
    Неблокирующее получение гео: возвращает только закэшированные данные.
    Никогда не ходит в сеть в контексте запроса; за обогащение отвечает
    schedule_geo_enrichment().
    """
    if not ip or ip in ('127.0.0.1', '::1'):
        return {}
    return cache.get(f'geo:{ip}') or {}


def schedule_geo_enrichment(event_id: int, ip: str) -> None:
    """Ставит фоновое обогащение события геоданными (не блокирует ответ)."""
    if not ip or ip in ('127.0.0.1', '::1'):
        return
    if cache.get(f'geo:{ip}', '__miss__') != '__miss__':
        return  # уже знаем (или уже знаем, что недоступно)
    with _geo_lock:
        if ip in _geo_inflight:
            return
        _geo_inflight.add(ip)
    try:
        _geo_pool.submit(_enrich_event, event_id, ip)
    except Exception:
        with _geo_lock:
            _geo_inflight.discard(ip)


class ContactRateThrottle(AnonRateThrottle):
    rate = '5/hour'


@api_view(['GET'])
def get_products(request) -> Response:
    """ 
    Endpoint to retrieve all products.
    Returns a list of products serialized in JSON format.
    If an error occurs during retrieval, it logs the error and returns a 500 status code.
    """
    try:
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)
    except Exception as e:
        logger.error(f"Error retrieving products: {e}")
        return Response({'message': 'Ошибка при получении продуктов.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@throttle_classes([ContactRateThrottle])
def send_contacts(request) -> Response:
    """
    Endpoint to send a contact request.
    Validates the request data and saves it if valid.
    Rate limited to 5 requests per hour per IP.
    """
    serializer = ContactRequestSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'success': True})
    return Response({'success': False, 'errors': serializer.errors}, status=400)


class TrackerRateThrottle(AnonRateThrottle):
    rate = '120/minute'


@api_view(['POST'])
@throttle_classes([TrackerRateThrottle])
@csrf_exempt
def track_event(request) -> Response:
    """
    Endpoint для приёма событий трекера.
    Принимает JSON: { event_type, url, metadata?, product?, category? }
    visitor_id и session_id берутся из cookie, IP и User-Agent — из запроса.
    """
    try:
        data = request.data
        event_type = data.get('event_type')
        url = data.get('url', '')

        if not event_type or not url:
            return Response(
                {'success': False, 'message': 'event_type и url обязательны'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid_types = [t[0] for t in TrackerEvent.EVENT_TYPES]
        if event_type not in valid_types:
            return Response(
                {'success': False, 'message': f'Неизвестный event_type: {event_type}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')

        metadata = data.get('metadata', {})
        geo_data = resolve_geo(ip)
        if geo_data:
            metadata['geo'] = geo_data

        event = TrackerEvent.objects.create(
            event_type=event_type,
            url=url,
            product=data.get('product', ''),
            category=data.get('category', ''),
            metadata=metadata,
            ip_address=ip,
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            visitor_id=request.COOKIES.get('visitor_id', ''),
            session_id=request.COOKIES.get('session_id', ''),
        )

        # Гео определяется в фоне — эндпоинт отвечает мгновенно.
        schedule_geo_enrichment(event.pk, ip)

        return Response({'success': True})
    except Exception as e:
        logger.error(f"Tracker error: {e}")
        return Response(
            {'success': False, 'message': 'Внутренняя ошибка'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
