<template>
  <div class="min-h-screen bg-slate-100 flex items-center justify-center p-4 sm:p-8">
    <div class="w-full max-w-4xl bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden grid grid-cols-1 md:grid-cols-2">
      <!-- Coluna Esquerda: Identidade do Sistema -->
      <div class="bg-slate-900 text-white p-8 sm:p-10 flex flex-col justify-between space-y-8">
        <div class="space-y-3">
          <p class="text-xs font-bold uppercase tracking-widest text-sky-400">
            {{ HOSPITAL_NAME }}
          </p>
          <h1 class="text-4xl font-extrabold tracking-tight text-white">
            SISPATO
          </h1>
          <p class="text-sm text-slate-300 leading-relaxed">
            Sistema de Rastreabilidade de Amostras, Controle de Bancadas e Gestão de Prazos do Serviço de Anatomia Patológica.
          </p>
        </div>

        <div class="border-t border-slate-700/80 pt-4 text-xs text-slate-400 space-y-1">
          <p class="font-semibold text-slate-200">{{ DEPARTMENT_NAME }}</p>
          <p>Versão {{ APP_VERSION }}</p>
        </div>
      </div>

      <!-- Coluna Direita: Formulário de Login -->
      <div class="p-6 sm:p-8 flex flex-col justify-center">
        <h2 class="text-2xl font-bold text-slate-800 text-center mb-6">Login</h2>

        <form @submit.prevent="handleLogin">
          <div class="mb-4">
            <label class="block text-sm font-bold text-slate-700 mb-2" for="username">
              Usuário
            </label>
            <input v-model="username" class="shadow-inner appearance-none border border-slate-300 rounded-lg w-full py-2.5 px-3 leading-tight focus:outline-none focus:ring-2 focus:ring-blue-600" id="username" type="text" placeholder="Digite seu usuário">
          </div>
          <div class="mb-5">
            <label class="block text-sm font-bold text-slate-700 mb-2" for="password">
              Senha
            </label>
            <div class="relative">
              <input v-model="password" class="shadow-inner appearance-none border border-slate-300 rounded-lg w-full py-2.5 px-3 pr-10 leading-tight focus:outline-none focus:ring-2 focus:ring-blue-600" id="password" :type="passwordFieldType" placeholder="******************">
              <button type="button" @click="togglePasswordVisibility" class="absolute inset-y-0 right-0 px-3 flex items-center text-gray-500">
                <component :is="passwordFieldType === 'password' ? EyeIcon : EyeSlashIcon" class="h-5 w-5" />
              </button>
            </div>
          </div>
          <div class="mb-5">
            <label class="flex items-center">
              <input type="checkbox" v-model="rememberMe" class="form-checkbox h-4 w-4 text-blue-600 rounded">
              <span class="ml-2 text-sm text-slate-600">Lembrar de mim</span>
            </label>
          </div>
          <div class="flex items-center justify-center space-x-3">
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

        <!-- Acesso Rápido por Perfil -->
        <div class="mt-6 pt-4 border-t border-slate-200">
          <div class="grid grid-cols-2 gap-1.5 text-xs">
            <button type="button" @click="entrarComPerfil('recepcao', '123456')" class="px-2 py-1.5 rounded bg-blue-50 hover:bg-blue-100 text-blue-900 font-semibold border border-blue-200">
              Recepcionista
            </button>
            <button type="button" @click="entrarComPerfil('tecnico', '123456')" class="px-2 py-1.5 rounded bg-amber-50 hover:bg-amber-100 text-amber-900 font-semibold border border-amber-200">
              Técnico Lab
            </button>
            <button type="button" @click="entrarComPerfil('residente', '123456')" class="px-2 py-1.5 rounded bg-purple-50 hover:bg-purple-100 text-purple-900 font-semibold border border-purple-200">
              Residente
            </button>
            <button type="button" @click="entrarComPerfil('patologista', '123456')" class="px-2 py-1.5 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-900 font-semibold border border-emerald-200">
              Patologista
            </button>
            <button type="button" @click="entrarComPerfil('admin', 'admin')" class="col-span-2 px-2 py-1.5 rounded bg-slate-800 hover:bg-slate-900 text-white font-semibold">
              Administrador
            </button>
          </div>
        </div>

        <div v-if="error" class="mt-4 bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded relative text-xs" role="alert">
          <strong class="font-bold">Erro: </strong>
          <span class="block sm:inline">{{ error }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '../stores/auth';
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