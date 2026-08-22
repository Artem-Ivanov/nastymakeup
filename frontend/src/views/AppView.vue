<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import SceneBackground from '@/components/SceneBackground.vue'
import { useSession } from '@/composables/useSession'

const { t } = useI18n()
const router = useRouter()
const session = useSession()
const loggingOut = ref(false)

async function logout(): Promise<void> {
  loggingOut.value = true
  try {
    await session.logout()
  } finally {
    await router.replace({ name: 'login' })
    loggingOut.value = false
  }
}
</script>

<template>
  <SceneBackground>
    <button
      class="logout-button"
      type="button"
      :disabled="loggingOut"
      @click="logout"
    >
      {{ loggingOut ? t('app.loggingOut') : t('app.logout') }}
    </button>
  </SceneBackground>
</template>
