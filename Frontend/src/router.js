import { createRouter, createWebHistory } from 'vue-router'

// import DisguiseMain from './pages/DisguiseMain.vue'
// import DisguiseResult from './pages/DisguiseResult.vue'
// import AppLectures from './AppLectures.vue';
// import LoginView from './pages/LoginView.vue';
// import ProductListView from './pages/ProductListView.vue';
// import ProductDetailView from './pages/ProductDetailView.vue';
// import CartView from './pages/CartView.vue';
import AiOpsDashboard from './pages/AiOpsDashboard.vue';


const routes = [
  {path: '/', redirect: '/dashboard'},
  // { path: "/", component: DisguiseMain },
  // { path: "/result", component: DisguiseResult },
  // { path: "/login", component: LoginView },
  // { path: "/products", component: ProductListView },
  // { path: "/products/:id", component: ProductDetailView },
  // { path: "/cart", component: CartView },
  { path: "/dashboard", component: AiOpsDashboard },
  { path: "/:pathMatch(.*)*", redirect: "/" },
  // {path: '/lectures', component: AppLectures},
];
const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;