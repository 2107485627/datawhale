import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './styles/base.css'

const app = createApp(App)

// 首次路由跳转就要读取登录身份，所以先注册 Pinia。
app.use(createPinia())
app.use(router)
app.mount('#app')
