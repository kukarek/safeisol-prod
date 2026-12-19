/**
 * Горизонтальные ленты товаров.
 * Раньше это была «карусель» со стрелками и сдвигом на 20% — стрелки убраны,
 * теперь лента прокручивается колесом мыши, свайпом и перетаскиванием,
 * а scroll-snap в CSS останавливает её ровно на карточках.
 */
(function () {
    'use strict';

    function initTrack(track) {
        if (!track || track.dataset.scrollReady === '1') return;
        track.dataset.scrollReady = '1';

        // ── Колесо мыши: вертикальное движение крутит ленту по горизонтали.
        // Когда лента у края — отдаём событие странице, чтобы она скроллилась.
        track.addEventListener('wheel', function (e) {
            if (e.ctrlKey) return;
            if (Math.abs(e.deltaY) < Math.abs(e.deltaX)) return;

            var maxScroll = track.scrollWidth - track.clientWidth;
            if (maxScroll <= 1) return;

            var atStart = track.scrollLeft <= 0;
            var atEnd = track.scrollLeft >= maxScroll - 1;
            if ((e.deltaY > 0 && atEnd) || (e.deltaY < 0 && atStart)) return;

            e.preventDefault();
            track.scrollLeft += e.deltaY;
        }, { passive: false });

        // ── Перетаскивание мышью (на тач-устройствах работает нативный свайп).
        var pressing = false;
        var startX = 0;
        var startScroll = 0;
        var dragged = false;

        track.addEventListener('pointerdown', function (e) {
            if (e.pointerType === 'touch') return;
            pressing = true;
            dragged = false;
            startX = e.clientX;
            startScroll = track.scrollLeft;
            track.classList.add('is-dragging');
        });

        track.addEventListener('pointermove', function (e) {
            if (!pressing) return;
            var dx = e.clientX - startX;
            if (Math.abs(dx) > 4) dragged = true;
            if (dragged) {
                e.preventDefault();
                track.scrollLeft = startScroll - dx;
            }
        });

        function stopPressing() {
            if (!pressing) return;
            pressing = false;
            // возвращаем плавную прокрутку и даём scroll-snap выровнять ленту
            track.classList.remove('is-dragging');
        }
        track.addEventListener('pointerup', stopPressing);
        track.addEventListener('pointerleave', stopPressing);
        track.addEventListener('pointercancel', stopPressing);

        // Если это было перетаскивание — не открываем карточку.
        track.addEventListener('click', function (e) {
            if (dragged) {
                e.preventDefault();
                e.stopPropagation();
                dragged = false;
            }
        }, true);
    }

    function initAll() {
        document.querySelectorAll('[data-scroll-track]').forEach(initTrack);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initAll);
    } else {
        initAll();
    }
})();
