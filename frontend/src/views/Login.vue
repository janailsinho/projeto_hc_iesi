<template>
  <div class="w-full max-w-md">
    <Card>
      <template #header>
        <h1 class="text-xl font-semibold text-center">Login</h1>
      </template>
      <form @submit.prevent="handleLogin">
        <div class="mb-4">
          <label class="block text-sm font-bold mb-2" for="username">
            Usuário
          </label>
          <input v-model="username" class="shadow-inner appearance-none border rounded w-full py-2 px-3 leading-tight focus:outline-none focus:shadow-outline" id="username" type="text" placeholder="E.g., EBSERHNET\\user">
        </div>
        <div class="mb-6">
          <label class="block text-sm font-bold mb-2" for="password">
            Senha
          </label>
          <div class="relative">
            <input v-model="password" class="shadow-inner appearance-none border rounded w-full py-2 px-3 pr-10 leading-tight focus:outline-none focus:shadow-outline" id="password" :type="passwordFieldType" placeholder="******************">
            <button type="button" @click="togglePasswordVisibility" class="absolute inset-y-0 right-0 px-3 flex items-center text-gray-500">
              <component :is="passwordFieldType === 'password' ? EyeIcon : EyeSlashIcon" class="h-5 w-5" />
            </button>
          </div>
        </div>
        <div class="mb-6">
          <label class="flex items-center">
            <input type="checkbox" v-model="rememberMe" class="form-checkbox h-5 w-5 text-orange-600">
            <span class="ml-2 text-sm">Lembrar de mim</span>
          </label>
        </div>
        <div class="flex items-center justify-center space-x-4">
          <Button type="button" variant="secondary" @click="clearForm" class="w-1/2 bg-gray-500 hover:bg-gray-600">
            <template #icon>
              <XCircleIcon class="h-5 w-5" />
            </template>
            Limpar
          </Button>
          <Button type="submit" variant="primary" :disabled="loading" class="w-1/2">
            <template #icon>
              <ArrowRightOnRectangleIcon class="h-5 w-5" />
            </template>
            {{ loading ? 'Autenticando...' : 'Entrar' }}
          </Button>
        </div>
      </form>

      <!-- Acesso Rápido por Perfil RBAC (Demonstração HC-UFPE) -->
      <div class="mt-5 pt-4 border-t border-slate-200">
        <p class="text-[11px] font-bold uppercase text-slate-500 mb-2 text-center">
          Contas de Demonstração por Perfil RBAC (1 Clique)
        </p>
        <div class="grid grid-cols-2 gap-1.5 text-xs">
          <button type="button" @click="entrarComPerfil('recepcao', '123456')" class="px-2 py-1.5 rounded bg-blue-50 hover:bg-blue-100 text-blue-900 font-semibold border border-blue-200">
            🧾 Recepcionista
          </button>
          <button type="button" @click="entrarComPerfil('tecnico', '123456')" class="px-2 py-1.5 rounded bg-amber-50 hover:bg-amber-100 text-amber-900 font-semibold border border-amber-200">
            🧪 Técnico Lab
          </button>
          <button type="button" @click="entrarComPerfil('residente', '123456')" class="px-2 py-1.5 rounded bg-purple-50 hover:bg-purple-100 text-purple-900 font-semibold border border-purple-200">
            🩺 Residente (Sem Liberar)
          </button>
          <button type="button" @click="entrarComPerfil('patologista', '123456')" class="px-2 py-1.5 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-900 font-semibold border border-emerald-200">
            ✅ Patologista (Staff)
          </button>
          <button type="button" @click="entrarComPerfil('admin', 'admin')" class="col-span-2 px-2 py-1.5 rounded bg-slate-800 hover:bg-slate-900 text-white font-semibold">
            🔐 Administrador (Acesso Total + Configs AD/RBAC)
          </button>
        </div>
      </div>
    </Card>
    <div v-if="error" class="mt-4 bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded relative" role="alert">
      <strong class="font-bold">Erro: </strong>
      <span class="block sm:inline">{{ error }}</span>
    </div>

    <!-- Rodapé de Versão -->
    <div class="mt-6 text-center text-xs text-gray-400 space-y-1">
      <p class="font-semibold text-gray-300">{{ HOSPITAL_NAME }}</p>
      <p class="text-gray-400">{{ DEPARTMENT_NAME }} | Versão {{ APP_VERSION }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '../stores/auth';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import { ArrowRightOnRectangleIcon, EyeIcon, EyeSlashIcon, XCircleIcon } from '@heroicons/vue/24/outline';
import { APP_VERSION, HOSPITAL_NAME, DEPARTMENT_NAME } from '../config/version';

const username = ref('');
const password = ref('');
const rememberMe = ref(false);
const error = ref('');
const loading = ref(false);
const passwordVisible = ref(false);

const router = useRouter();
const authStore = useAuthStore();

const passwordFieldType = computed(() => passwordVisible.value ? 'text' : 'password');

const togglePasswordVisibility = () => {
  passwordVisible.value = !passwordVisible.value;
};

const clearForm = () => {
  username.value = '';
  password.value = '';
  rememberMe.value = false;
  error.value = '';
};

const entrarComPerfil = async (u: string, p: string) => {
  username.value = u;
  password.value = p;
  await handleLogin();
};

const handleLogin = async () => {
  if (!username.value.trim() || !password.value) {
    error.value = 'Informe seu usuário e senha corporativos.';
    return;
  }
  loading.value = true;
  error.value = '';
  try {
    await authStore.login(username.value.trim(), password.value, rememberMe.value);
    await router.push('/sap');
  } catch (e: any) {
    error.value = e?.response?.data?.detail || 'Credenciais inválidas. Verifique seu usuário e senha.';
  } finally {
    loading.value = false;
  }
};
</script>