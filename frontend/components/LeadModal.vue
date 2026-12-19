<script setup lang="ts">
const route = useRoute()
const questionnaires = useState<Array<{ src: string; name?: string }>>('lead-questionnaires', () => [])

const visible = ref(false)
const opened = ref(false)
const submitting = ref(false)
const pageTitle = ref('')
let closeTimer: ReturnType<typeof setTimeout> | null = null
let savedScroll = 0
let scrollLocked = false

function sectionTitle(): string {
  const el =
    document.querySelector('.section-title') ||
    document.querySelector('.products-title') ||
    document.querySelector('.main-title') ||
    document.querySelector('h1')
  const text = el ? el.textContent : document.title
  return (text || '').replace(/\s+/g, ' ').trim()
}

function syncPageTitle() {
  pageTitle.value = sectionTitle()
}

/* Scroll lock ported from modal_form.js (position: fixed keeps iOS from scrolling behind the form). */
function lockScroll() {
  if (scrollLocked) return
  savedScroll = window.scrollY || document.documentElement.scrollTop || 0
  document.body.style.position = 'fixed'
  document.body.style.top = `-${savedScroll}px`
  document.body.style.left = '0'
  document.body.style.right = '0'
  document.body.style.width = '100%'
  document.body.style.overflow = 'hidden'
  document.documentElement.style.overflow = 'hidden'
  scrollLocked = true
}

function unlockScroll(restorePosition = true) {
  if (!scrollLocked) return
  document.body.style.position = ''
  document.body.style.top = ''
  document.body.style.left = ''
  document.body.style.right = ''
  document.body.style.width = ''
  document.body.style.overflow = ''
  document.documentElement.style.overflow = ''
  scrollLocked = false
  if (restorePosition) window.scrollTo(0, savedScroll)
}

function clearCloseTimer() {
  if (closeTimer) {
    clearTimeout(closeTimer)
    closeTimer = null
  }
}

function openModal() {
  syncPageTitle()
  clearCloseTimer()
  visible.value = true
  lockScroll()
  nextTick(() => requestAnimationFrame(() => { opened.value = true }))
}

function closeModal(immediate = false, restorePosition = true) {
  if (!visible.value) {
    if (scrollLocked) unlockScroll(false)
    return
  }
  opened.value = false
  clearCloseTimer()
  if (immediate) {
    visible.value = false
    unlockScroll(restorePosition)
    return
  }
  closeTimer = setTimeout(() => {
    visible.value = false
    unlockScroll(restorePosition)
    closeTimer = null
  }, 300)
}

function onBackdrop(event: MouseEvent) {
  if (event.target === event.currentTarget) closeModal()
}

function onTouchMove(event: TouchEvent) {
  const target = event.target as Element | null
  if (!target?.closest('.modal-form-content')) event.preventDefault()
}

function onDocumentClick(event: MouseEvent) {
  const target = event.target as Element | null
  if (target?.closest('.openModalForm')) openModal()
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && visible.value) closeModal()
}

async function onSubmit(event: Event) {
  if (submitting.value) return
  submitting.value = true
  syncPageTitle()
  const form = event.target as HTMLFormElement
  const formData = new FormData(form)
  // Hidden input value is bound to pageTitle; make sure it is current.
  formData.set('page_title', pageTitle.value)
  try {
    const response = await fetch('/api/send_contacts/', {
      method: 'POST',
      body: formData,
    })
    // 409 duplicate lead: exact wording, no 'Ошибка:' prefix, modal stays open.
    if (response.status === 409) {
      alert('Заявка уже отправлена.')
      return
    }
    let data: any = null
    try {
      data = await response.json()
    } catch {
      data = null
    }
    if (data && data.code === 'duplicate') {
      alert('Заявка уже отправлена.')
      return
    }
    // 429 general per-IP rate limit: show the server message, never the duplicate text.
    if (response.status === 429) {
      let detail = ''
      if (data) {
        if (typeof data.detail === 'string') detail = data.detail
        else if (typeof data.message === 'string') detail = data.message
      }
      alert(detail || 'Слишком много заявок. Попробуйте позже.')
      return
    }
    if (!response.ok) {
      let message = ''
      if (data && data.errors && typeof data.errors === 'object') {
        message = Object.values(data.errors).flat().map(String).join(' ')
      }
      if (!message && data && typeof data.message === 'string') message = data.message
      alert('Ошибка: ' + (message || `Ошибка при отправке. Код ответа: ${response.status}`))
      return
    }
    if (data && data.success) {
      alert('Заявка принята!')
      closeModal()
    } else {
      alert('Ошибка: ' + ((data && data.message) || 'Не удалось отправить заявку.'))
    }
  } catch (error) {
    alert('Ошибка: ' + ((error as Error)?.message || 'Не удалось отправить заявку.'))
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
  clearCloseTimer()
  unlockScroll(false)
})

// A route change closes the global modal; the new page must not stay scroll-locked.
watch(
  () => route.fullPath,
  () => {
    if (visible.value || scrollLocked) closeModal(true, false)
  },
)
</script>

<template>
  <div
    id="modal-form"
    class="modal-form"
    :style="{ display: visible ? 'flex' : 'none', opacity: opened ? 1 : 0 }"
    @click="onBackdrop"
    @touchmove="onTouchMove"
  >
    <div class="modal-form-content">
      <button id="closeFormBtn" type="button" class="close-form" aria-label="Закрыть форму" @click="closeModal()">
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
          <path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
        </svg>
      </button>
      <h2 class="modal-form-title">Оставить заявку</h2>
      <form id="contactForm" @submit.prevent="onSubmit">
        <input id="pageTitleInput" v-model="pageTitle" type="hidden" name="page_title">
        <input type="text" name="name" placeholder="Имя" required>
        <input type="tel" name="phone" placeholder="Телефон" required>
        <input type="email" name="email" placeholder="Почта" required>
        <textarea name="comment" placeholder="Комментарий"></textarea>
        <button type="submit" class="submit-btn" :disabled="submitting">Отправить</button>
      </form>
      <a
        v-for="doc in questionnaires"
        :key="doc.src"
        class="questionnaire"
        :href="documentUrl(doc.src)"
      >Скачать опросный лист .docs</a>
    </div>
  </div>
</template>