import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import { createApp } from 'vue'

import 'element-plus/dist/index.css'

import App from './App.vue'
import { router } from './router'
import { pinia } from './stores'
import './styles/tokens.css'
import './styles/base.css'
import './styles/element-theme.css'
import './styles/layout.css'
import './styles/forms.css'

createApp(App).use(pinia).use(router).use(ElementPlus, { locale: zhCn }).mount('#app')
