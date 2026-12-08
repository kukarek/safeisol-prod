window.addEventListener('load', () => {
    const modal_form = document.getElementById('modal-form');
    const openModalBtns = document.querySelectorAll('.openModalForm'); // все кнопки «Оставить заявку»
    const pageTitleInput = document.getElementById('pageTitleInput');
    let savedScroll = 0;

    // Заголовок раздела, с которого открыли форму: только текст, без URL.
    function sectionTitle() {
        const el = document.querySelector('.section-title')
            || document.querySelector('.products-title')
            || document.querySelector('.main-title')
            || document.querySelector('h1');
        const text = el ? el.textContent : document.title;
        return (text || '').replace(/\s+/g, ' ').trim();
    }

    function syncPageTitle() {
        if (pageTitleInput) {
            pageTitleInput.value = sectionTitle();
        }
    }

    // Пока форма открыта — страница под ней не прокручивается.
    // На iOS надёжнее всего «заморозить» body через position: fixed.
    function lockScroll() {
        savedScroll = window.scrollY || document.documentElement.scrollTop || 0;
        document.body.style.position = 'fixed';
        document.body.style.top = `-${savedScroll}px`;
        document.body.style.left = '0';
        document.body.style.right = '0';
        document.body.style.width = '100%';
        document.body.style.overflow = 'hidden';
        document.documentElement.style.overflow = 'hidden';
    }

    function unlockScroll() {
        document.body.style.position = '';
        document.body.style.top = '';
        document.body.style.left = '';
        document.body.style.right = '';
        document.body.style.width = '';
        document.body.style.overflow = '';
        document.documentElement.style.overflow = '';
        window.scrollTo(0, savedScroll);
    }

    function openModal() {
        syncPageTitle();
        modal_form.style.display = 'flex';
        lockScroll();
        requestAnimationFrame(() => {
            modal_form.style.opacity = 1; // плавное появление
        });
    }

    function closeModal() {
        modal_form.style.opacity = 0; // плавное исчезновение
        setTimeout(() => {
            modal_form.style.display = 'none';
            unlockScroll();
        }, 300); // задержка должна соответствовать времени анимации
    }

    openModalBtns.forEach(button => {
        button.addEventListener('click', openModal);
    });

    // Клик вне содержимого — закрыть
    window.addEventListener('click', (e) => {
        if (e.target === modal_form && modal_form.style.display === 'flex') {
            closeModal();
        }
    });

    // Крестик
    const closeFormBtn = document.getElementById('closeFormBtn');
    if (closeFormBtn) {
        closeFormBtn.addEventListener('click', closeModal);
    }

    // Esc
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal_form.style.display === 'flex') {
            closeModal();
        }
    });

    // Не даём фону прокручиваться пальцем (iOS/Android)
    modal_form.addEventListener('touchmove', (e) => {
        const content = e.target.closest('.modal-form-content');
        if (!content) {
            e.preventDefault();
        }
    }, { passive: false });

    const contactForm = document.getElementById('contactForm');
    if (!contactForm) return;

    contactForm.addEventListener('submit', (e) => {
        e.preventDefault();

        syncPageTitle();

        const form = e.target;
        const formData = new FormData(form);

        fetch('/api/send_contacts/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                if (response.status === 429) {
                    throw new Error('Заявка уже отправлена.');
                }
                throw new Error('Ошибка при отправке. Код ответа: ' + response.status);
            }
            return response.json().catch(error => {
                throw new Error('Ошибка при обработке ответа от сервера: ' + error.message);
            });
        })
        .then(data => {
            if (data.success) {
                alert('Заявка принята!');
                closeModal();
            } else {
                alert('Ошибка: ' + data.message);
            }
        })
        .catch(error => {
            alert('Ошибка: ' + error.message);
        });

        function getCookie(name) {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        }
    });
});
