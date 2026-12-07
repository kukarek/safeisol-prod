"""Конфигурация Gunicorn для продакшена.

Раньше gunicorn запускался без этих параметров, то есть с ОДНИМ синхронным
воркером. Любой медленный запрос (например, трекер, ходивший во внешний
гео-API) блокировал весь сайт: страницы ждали по 4-8 секунд.

Здесь: два процесса с потоками (gthread) — сайт обслуживает несколько
запросов одновременно даже на маленьком VPS (868 МБ RAM).
"""

import os

bind = "0.0.0.0:8000"

# 2 процесса x 4 потока = до 8 параллельных запросов при ~160 МБ RAM.
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "4"))
worker_class = "gthread"

timeout = 60
graceful_timeout = 30
# Keep-alive для соединений от nginx: не пересоздаём TCP на каждый запрос.
keepalive = 15

# Периодический перезапуск воркеров — страховка от утечек памяти.
max_requests = 800
max_requests_jitter = 100

accesslog = "-"
errorlog = "-"
loglevel = "info"
access_log_format = '%(h)s "%(r)s" %(s)s %(b)s %(M)sms'
