import { createApp } from "vue"
import { createPinia } from "pinia"
import VueKonva from "vue-konva"
import App from "./App.vue"
import router from "./router"
import "./assets/styles/main.scss"

// Element Plus 命令式组件样式（auto-import 不会自动处理）
import "element-plus/es/components/message/style/css"
import "element-plus/es/components/message-box/style/css"
import "element-plus/es/components/notification/style/css"
import "element-plus/es/components/loading/style/css"

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(VueKonva)

app.mount("#app")
