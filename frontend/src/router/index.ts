import { createRouter, createWebHistory } from "vue-router"

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      redirect: "/image-source"
    },
    {
      path: "/image-source",
      name: "ImageSource",
      component: () => import("@/views/ImageSourceView.vue"),
      meta: { title: "ͼԴ����" }
    },
    {
      path: "/scenario",
      name: "Scenario",
      component: () => import("@/views/ScenarioView.vue"),
      meta: { title: "��������" }
    },
    {
      path: "/simulation",
      name: "Simulation",
      component: () => import("@/views/SimulationView.vue"),
      meta: { title: "推演运行" }
    },
    {
      path: "/component-management",
      name: "ComponentManagement",
      component: () => import("@/views/ComponentManagementView.vue"),
      meta: { title: "组件管理" }
    }
  ]
})

export default router
