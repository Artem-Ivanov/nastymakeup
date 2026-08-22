<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import { ApiError, type ApiErrorCode } from '@/api/auth'
import SceneBackground from '@/components/SceneBackground.vue'
import { useSession } from '@/composables/useSession'

const { t } = useI18n()
const router = useRouter()
const session = useSession()

const email = ref('')
const password = ref('')
const submitting = ref(false)
const errorCode = ref<ApiErrorCode | null>(null)

async function submit(): Promise<void> {
  submitting.value = true
  errorCode.value = null
  try {
    await session.login(email.value, password.value)
    await router.replace({ name: 'app' })
  } catch (error) {
    errorCode.value = error instanceof ApiError ? error.code : 'UNKNOWN'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <SceneBackground>
    <div class="auth-layout">
      <section class="brand-panel">
        <div class="brand-panel__logo">
          {{ t('brand.name') }}
        </div>
        <div class="brand-panel__copy">
          <h1>{{ t('brand.title') }}</h1>
          <p>{{ t('brand.subtitle') }}</p>
        </div>
      </section>

      <div class="login-panel-wrap">
        <section class="login-panel">
          <div class="login-panel__eyebrow">
            {{ t('login.eyebrow') }}
          </div>
          <h2>{{ t('login.title') }}</h2>
          <p class="login-panel__lead">
            {{ t('login.lead') }}
          </p>

          <form @submit.prevent="submit">
            <label for="email">{{ t('login.emailLabel') }}</label>
            <input
              id="email"
              v-model="email"
              name="email"
              type="email"
              autocomplete="email"
              :placeholder="t('login.emailPlaceholder')"
              :aria-invalid="Boolean(errorCode)"
              required
            />

            <label for="password">{{ t('login.passwordLabel') }}</label>
            <input
              id="password"
              v-model="password"
              name="password"
              type="password"
              autocomplete="current-password"
              :placeholder="t('login.passwordPlaceholder')"
              :aria-invalid="Boolean(errorCode)"
              required
            />

            <button type="submit" :disabled="submitting">
              {{ submitting ? t('login.submitting') : t('login.submit') }}
            </button>
          </form>

          <p class="login-panel__message" role="alert" aria-live="polite">
            {{ errorCode ? t(`errors.${errorCode}`) : '' }}
          </p>
        </section>
      </div>
    </div>
  </SceneBackground>
</template>
