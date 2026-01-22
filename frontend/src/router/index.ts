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
      meta: { title: "图源管理" }
    },
    {
      path: "/scenario",
      name: "Scenario",
      component: () => import("@/views/ScenarioView.vue"),
      meta: { title: "场景管理" }
    },
    {
      path: "/simulation",
      name: "Simulation",
      component: () => import("@/views/SimulationView.vue"),
      meta: { title: "仿真播放" }
    }
  ]
})

export default router
