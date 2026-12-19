#!/usr/bin/env bash
#
# Деплой safeisol на сервере.
#
# Код монтируется в контейнер из этого git-чекаута (см. docker-compose.yml),
# поэтому деплой — это git pull + миграции + collectstatic + restart.
# Пересборка образа нужна только когда меняются Dockerfile/requirements.
#
# Использование:  ./deploy.sh [branch]
# Проверка без изменений:  ./deploy.sh   (просто прогонит все шаги)

set -Eeuo pipefail
cd "$(dirname "$(readlink -f "$0")")"

BRANCH="${1:-main}"
DOMAIN="${DOMAIN:-https://safeisol.ru}"
COMPOSE=(docker compose)

c()   { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m!! %s\033[0m\n' "$*" >&2; exit 1; }
trap 'die "прервано на строке $LINENO"' ERR

# Retired after the 2026-12-19 production cutover to Nuxt 3 + FastAPI.
# Keeping this guard prevents the legacy Django stack from being started by
# accident while the new stack owns ports 80/443.
die "Legacy Django deployment is retired. Production now runs the Nuxt 3/FastAPI stack; see docs/production-deployment.md (including the rollback procedure)."

[[ -z "$(git status --porcelain --untracked-files=no)" ]] || die "в каталоге есть локальные изменения — уберите их перед деплоем"

PREV="$(git rev-parse --short HEAD)"
c "Развёрнуто сейчас: $PREV"

c "Забираю origin/$BRANCH"
git fetch --prune origin "$BRANCH"
git reset --hard "origin/$BRANCH"
NEW="$(git rev-parse --short HEAD)"
c "Новый коммит: $NEW"

CHANGED="$(git diff --name-only "$PREV" "$NEW" || true)"
if [[ -z "$CHANGED" ]]; then
    c "Код не менялся — только проверю состояние"
else
    printf '%s\n' "$CHANGED" | sed 's/^/    /'
fi

# collectstatic пропускает файлы, у которых mtime на диске новее исходника.
# После checkout все файлы получают время чекаута, поэтому изменённую
# статику «освежаем», иначе css/js/картинки не доедут до nginx.
git diff --name-only -z "$PREV" "$NEW" -- main/static static | xargs -0 -r touch --

if grep -qE '(^Dockerfile$|^requirements\.txt$|^requirements/)' <<<"$CHANGED"; then
    c "Менялись Dockerfile/requirements — пересобираю образ"
    "${COMPOSE[@]}" build || die "сборка не удалась, работающая версия не тронута"
    "${COMPOSE[@]}" up -d
else
    "${COMPOSE[@]}" up -d --no-build
fi

if [[ -n "$CHANGED" ]]; then
    c "Перезапускаю web и celery (подхватить новый код)"
    "${COMPOSE[@]}" restart web celery
    sleep 5
fi

c "Миграции"
"${COMPOSE[@]}" exec -T web python manage.py migrate --noinput | tail -3

c "Собираю статику"
"${COMPOSE[@]}" run --rm --no-deps web python manage.py collectstatic --noinput | tail -2

c "Пересоздаю nginx (web мог получить новый IP)"
"${COMPOSE[@]}" up -d --force-recreate nginx

c "Проверяю сайт"
ok=0
for _ in $(seq 1 30); do
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$DOMAIN/" || true)"
    if [[ "$code" == "200" ]]; then ok=1; break; fi
    sleep 2
done
if [[ $ok -ne 1 ]]; then
    "${COMPOSE[@]}" logs --tail 40 web || true
    die "сайт не отвечает 200"
fi

c "Готово: $PREV → $NEW"
"${COMPOSE[@]}" ps --format '{{.Name}}  {{.Status}}'
