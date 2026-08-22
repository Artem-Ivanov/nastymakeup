import { createApp } from 'vue'

import App from '@/App.vue'
import '@/assets/auth.css'
import { i18n } from '@/i18n'
import { router } from '@/router'

document.title = i18n.global.t('meta.title')
createApp(App).use(i18n).use(router).mount('#app')
