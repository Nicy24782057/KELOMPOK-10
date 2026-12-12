import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import vuetify from './plugins/vuetify'
import '@fontsource-variable/plus-jakarta-sans'
import '@mdi/font/css/materialdesignicons.css'
import './style.css'

createApp(App).use(router).use(vuetify).mount('#app')
