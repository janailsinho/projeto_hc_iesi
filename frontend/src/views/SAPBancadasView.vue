<template>
  <div class="min-h-screen bg-slate-50 p-3 sm:p-6 space-y-4 sm:space-y-6">
    <!-- Cabeçalho Operacional das Bancadas -->
    <header class="flex flex-col justify-between gap-3 lg:flex-row lg:items-center bg-white p-4 sm:p-5 rounded-xl shadow-sm border border-slate-200">
      <div>
        <h1 class="text-lg sm:text-2xl md:text-3xl font-extrabold text-blue-900 tracking-tight">
          Bancadas Laboratoriais e Diagnósticas (SAP)
        </h1>
        <p class="text-xs sm:text-sm text-slate-600 mt-1">
          Macroscopia com Máscaras & Fragmentos • Processamento (HE + Coloração Especial) • Microscopia, Quebra-Cabeça IHQ & Liberação Staff
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 sm:gap-3">
        <!-- Simulador RBAC (RF002 + Reunião 2 págs. 9-11: Residente faz Macro e Micro, mas só Patologista Staff libera) -->
        <div class="bg-slate-100 px-3 py-2 rounded-lg border border-slate-300 flex items-center gap-2">
          <span class="text-xs font-bold uppercase text-slate-500">Perfil Logado:</span>
          <select
            v-model="perfilAtivo"
            :disabled="authStore.isAuthenticated && !authStore.isAdmin"
            class="bg-transparent text-xs font-bold text-blue-900 focus:outline-none cursor-pointer disabled:cursor-not-allowed disabled:opacity-75"
          >
            <option value="Macroscopista">Macroscopista (Técnico)</option>
            <option value="Técnico de Laboratório">Técnico de Laboratório (Histotécnico)</option>
            <option value="Residente">Residente (Macro Complexa & Laudo Prévio)</option>
            <option value="Médico Patologista">Médico Patologista — Staff (Revisão & Liberação)</option>
          </select>
        </div>

        <input
          v-model="operadorLogado"
          :disabled="authStore.isAuthenticated && !authStore.isAdmin"
          type="text"
          placeholder="Operador (ex: tecnico.macro1)"
          class="border border-slate-300 rounded-lg px-3 py-1.5 text-xs bg-white w-40 font-semibold disabled:bg-slate-100"
        />
      </div>
    </header>

    <!-- Abas das 3 Etapas Laboratoriais -->
    <div class="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
      <button
        v-if="podeVerMacro"
        @click="selecionarAbaSetor('MACRO')"
        :class="abaSetor === 'MACRO' ? 'bg-blue-800 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <ScissorsIcon class="w-4 h-4 shrink-0" />
        Macroscopia (Máscaras, Fragmentos 1–10/Vários & Cassetes)
      </button>
      <button
        v-if="podeVerProc"
        @click="selecionarAbaSetor('PROC')"
        :class="abaSetor === 'PROC' ? 'bg-indigo-700 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <BeakerIcon class="w-4 h-4 shrink-0" />
        Processamento Técnico (1 Cassete → Bloco → Lâmina HE + Col. Especial)
      </button>
      <button
        v-if="podeVerMicro"
        @click="selecionarAbaSetor('MICRO')"
        :class="abaSetor === 'MICRO' ? 'bg-purple-800 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <CpuChipIcon class="w-4 h-4 shrink-0" />
        Microscopia (Laudo Prévio, Painel Anticorpos IHQ & Liberação Staff)
      </button>
    </div>

    <!-- Barra Universal de Bipagem QR Code + Filtro por Profissional Atribuído (3 Técnicos + 6 Residentes) -->
    <div class="bg-white p-4 sm:p-5 rounded-xl shadow-sm border border-slate-200 grid grid-cols-1 lg:grid-cols-4 gap-4">
      <div class="lg:col-span-2">
        <label class="block text-xs font-bold uppercase text-slate-700 mb-1.5">
          Bipar QR Code do Subproduto (Frasco, Cassete, Bloco ou Lâmina) ou Digitar Código SAP:
        </label>
        <div class="flex gap-2">
          <input
            v-model="codigoBipado"
            @keyup.enter="identificarSubproduto"
            type="text"
            placeholder="Bipe aqui com o leitor HID (ex: HP-2026-001, CAS-..., LAM-...)"
            class="flex-1 border border-slate-300 rounded-lg px-3.5 py-2 text-sm focus:ring-2 focus:ring-blue-600 focus:outline-none"
          />
          <button
            @click="identificarSubproduto"
            class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-4 py-2 rounded-lg text-xs shadow transition inline-flex items-center gap-1.5">
            <QrCodeIcon class="w-4 h-4 shrink-0" />
            Identificar
          </button>
        </div>
      </div>

      <div>
        <label class="block text-xs font-bold uppercase text-slate-700 mb-1.5">
          Filtrar Fila por Profissional (3 Téc. / 6 Res.):
        </label>
        <select
          v-model="filtroProfissional"
          class="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs bg-white font-semibold"
        >
          <option value="">Todos os 9 Profissionais (Mostrar Tudo)</option>
          <option v-for="prof in catalogos.equipe_macroscopia" :key="prof.login" :value="prof.login">
            {{ prof.nome }}
          </option>
        </select>
      </div>

      <div>
        <label class="block text-xs font-bold uppercase text-slate-700 mb-1.5">
          Selecionar Exame da Fila ({{ filaFiltradaPorProfissional.length }}):
        </label>
        <select
          :value="exameAtivo?.codigo_sap || ''"
          @change="(e: any) => selecionarExameDaFila(e.target.value)"
          class="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs bg-white font-semibold"
        >
          <option value="">-- Selecionar exame recebido --</option>
          <option v-for="ex in filaFiltradaPorProfissional" :key="ex.codigo_sap" :value="ex.codigo_sap">
            {{ ex.codigo_sap }} (#{{ ex.codigo_solicitacao }}) — {{ ex.nome_paciente }} [{{ ex.atribuido_para || 'S/ Atrib.' }}]
          </option>
        </select>
      </div>
    </div>

    <!-- NÍVEL 1: Lista Visível de Amostras Vindas da Recepção -->
    <div v-if="!exameAtivo && filaFiltradaPorProfissional.length > 0" class="bg-white p-4 rounded-xl shadow-sm border border-slate-200 space-y-2.5">
      <div class="flex items-center justify-between">
        <h2 class="text-xs font-extrabold uppercase text-slate-700 flex items-center gap-1.5">
          <ClipboardDocumentListIcon class="w-4 h-4 text-blue-800 shrink-0" />
          Lista de Amostras da Recepção / Bancadas ({{ filaFiltradaPorProfissional.length }})
        </h2>
        <span class="text-[11px] text-slate-500">Clique em uma amostra para continuar</span>
      </div>
      <div class="flex flex-col gap-2 max-h-[28rem] overflow-y-auto pr-1">
        <button
          v-for="ex in filaFiltradaPorProfissional"
          :key="`card-${ex.codigo_sap}`"
          type="button"
          @click="selecionarExameDaFila(ex.codigo_sap)"
          :class="[
            'w-full text-left px-3.5 py-2.5 rounded-xl border transition text-xs flex flex-wrap items-center justify-between gap-2',
            exameAtivo?.codigo_sap === ex.codigo_sap
              ? 'bg-blue-50 border-blue-600 ring-2 ring-blue-500/40 shadow-sm'
              : (ex.sigla_exame === 'CO' || ex.urgente)
              ? 'bg-red-50/70 border-red-300 hover:bg-red-100/70'
              : 'bg-slate-50 border-slate-200 hover:bg-slate-100'
          ]"
        >
          <div class="flex flex-wrap items-center gap-2 min-w-0">
            <span class="font-mono font-extrabold text-blue-900">{{ ex.codigo_sap }}</span>
            <span
              v-if="ex.sigla_exame === 'CO' || ex.urgente"
              class="px-1.5 py-0.5 bg-red-600 text-white text-[10px] font-extrabold uppercase rounded inline-flex items-center gap-1"
            >
              <ExclamationTriangleIcon class="w-3 h-3 shrink-0" />
              CO / Urgente
            </span>
            <span class="font-bold text-slate-800 truncate">{{ ex.nome_paciente }}</span>
            <span class="text-[11px] text-slate-500">(#{{ ex.codigo_solicitacao }})</span>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span
              v-if="ex.status_revisao_patologista === 'REPROVADO'"
              class="px-2 py-0.5 rounded bg-rose-100 text-rose-800 border border-rose-300 text-[10px] font-bold inline-flex items-center gap-1"
            >
              <ExclamationTriangleIcon class="w-3 h-3 shrink-0" />
              Devolvido p/ Correção
            </span>
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold"
              :class="ex.etapa_atual === 'Macroscopia' ? 'bg-amber-100 text-amber-900' : 'bg-blue-100 text-blue-900'"
            >
              {{ ex.etapa_atual }}
            </span>
            <span class="inline-flex items-center gap-1 text-[11px] font-bold" :class="ex.retirado_recepcao ? 'text-emerald-700' : 'text-amber-700'">
              <CheckCircleIcon v-if="ex.retirado_recepcao" class="w-3.5 h-3.5 shrink-0" />
              <LockClosedIcon v-else class="w-3.5 h-3.5 shrink-0" />
              {{ ex.retirado_recepcao ? 'Retirado' : 'Pendente' }}
            </span>
          </div>
        </button>
      </div>
    </div>

    <!-- Mensagens de Feedback -->
    <div v-if="mensagemSucesso" class="p-4 bg-emerald-100 border-l-4 border-emerald-600 text-emerald-900 text-xs font-semibold rounded-lg flex items-center gap-2">
      <CheckCircleIcon class="w-4 h-4 text-emerald-700 shrink-0" />
      <span>{{ mensagemSucesso }}</span>
    </div>
    <div v-if="mensagemErro" class="p-4 bg-rose-100 border-l-4 border-rose-600 text-rose-900 text-xs font-semibold rounded-lg flex items-center gap-2">
      <ExclamationTriangleIcon class="w-4 h-4 text-rose-700 shrink-0" />
      <span>{{ mensagemErro }}</span>
    </div>

    <!-- Estado Vazio (quando não há amostras na lista) -->
    <div v-if="!exameAtivo && filaFiltradaPorProfissional.length === 0" class="bg-white p-10 rounded-xl border border-slate-200 text-center space-y-2">
      <p class="text-base font-bold text-slate-700">Nenhuma amostra encontrada na fila</p>
      <p class="text-xs text-slate-500">
        Bipe o QR Code do frasco/cassete/lâmina acima ou receba uma amostra na Recepção.
      </p>
    </div>

    <!-- ======================================================================= -->
    <!-- NÍVEL 2: CONFIRMAÇÃO DE RETIRADA NA RECEPÇÃO (ANTES DA BANCADA)         -->
    <!-- ======================================================================= -->
    <div v-if="exameAtivo && !retiradaConfirmada" class="max-w-2xl mx-auto bg-white p-6 rounded-2xl shadow-sm border border-indigo-200 space-y-5 text-xs">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b pb-3">
        <div>
          <span class="text-[11px] font-bold uppercase text-indigo-700 block">Etapa de Custódia — Retirada na Recepção</span>
          <h2 class="text-lg font-extrabold text-slate-900 flex items-center gap-2 flex-wrap">
            <LockClosedIcon class="w-5 h-5 text-indigo-700 shrink-0" />
            Confirmar Retirada ({{ exameAtivo.codigo_sap }})
            <span v-if="exameAtivo.sigla_exame === 'CO' || exameAtivo.urgente" class="px-2 py-0.5 bg-red-600 text-white text-[10px] rounded uppercase inline-flex items-center gap-1">
              <ExclamationTriangleIcon class="w-3 h-3 shrink-0" />
              CO / Urgente
            </span>
          </h2>
        </div>
        <button
          type="button"
          @click="voltarParaLista"
          class="px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold text-xs transition"
        >
          ← Voltar para a Lista
        </button>
      </div>

      <div class="p-3.5 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
        <p class="font-bold text-slate-800 text-sm">{{ exameAtivo.nome_paciente }} (Pront: {{ exameAtivo.prontuario_paciente || 'SUS' }})</p>
        <p class="text-slate-600">Solicitação AGHU: #{{ exameAtivo.codigo_solicitacao }} • {{ exameAtivo.tipo_exame }} • Etapa: <strong>{{ exameAtivo.etapa_atual }}</strong></p>
        <p class="text-slate-500">{{ exameAtivo.informacoes_clinicas || 'Sem informações clínicas adicionais.' }}</p>
      </div>

      <div class="space-y-3">
        <div>
          <label class="font-bold text-slate-700 block mb-1">Profissional que Está Retirando na Recepção (Login):</label>
          <select v-model="formRetirada.login_tecnico" class="w-full border rounded-lg px-3 py-2 bg-white font-semibold">
            <option v-for="prof in catalogos.equipe_macroscopia" :key="prof.login" :value="prof.login">
              {{ prof.login }} — {{ prof.nome }}
            </option>
          </select>
        </div>
        <div>
          <label class="font-bold text-slate-700 block mb-1">Senha Corporativa para Assinar a Retirada:</label>
          <input
            v-model="formRetirada.senha_tecnico"
            type="password"
            placeholder="Digite sua senha para confirmar a retirada..."
            class="w-full border rounded-lg px-3 py-2"
          />
        </div>
        <div>
          <label class="font-bold text-slate-700 block mb-1">Atribuir Análise Macroscópica para:</label>
          <select v-model="formRetirada.atribuido_para" class="w-full border rounded-lg px-3 py-2 bg-white font-semibold">
            <option v-for="prof in catalogos.equipe_macroscopia" :key="prof.login" :value="prof.login">
              {{ prof.nome }}
            </option>
          </select>
        </div>
      </div>

      <div class="flex justify-end gap-2 pt-2 border-t">
        <button
          type="button"
          @click="voltarParaLista"
          class="px-4 py-2.5 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded-lg font-semibold"
        >
          ← Voltar
        </button>
        <button
          type="button"
          @click="confirmarRetiradaAtribuicao"
          class="px-5 py-2.5 bg-indigo-700 hover:bg-indigo-800 text-white rounded-lg font-bold shadow inline-flex items-center gap-1.5"
        >
          <CheckCircleIcon class="w-4 h-4 shrink-0" />
          Autenticar Retirada e Abrir Bancada
        </button>
      </div>
    </div>

    <!-- ======================================================================= -->
    <!-- NÍVEL 3: PAINEL DE TRABALHO DO EXAME IDENTIFICADO (BANCADA)             -->
    <!-- ======================================================================= -->
    <div v-if="exameAtivo && retiradaConfirmada" class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-2 bg-white px-4 py-3 rounded-xl border border-slate-200 shadow-sm text-xs">
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="voltarParaLista"
            class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold transition"
          >
            ← Voltar para a Lista de Amostras
          </button>
          <span class="font-mono font-extrabold text-blue-900">{{ exameAtivo.codigo_sap }}</span>
          <span class="text-slate-600 font-semibold">— {{ exameAtivo.nome_paciente }}</span>
        </div>
        <span class="px-2.5 py-0.5 bg-emerald-100 text-emerald-900 rounded-full font-bold text-[11px] inline-flex items-center gap-1">
          <CheckCircleIcon class="w-3.5 h-3.5 shrink-0" />
          Retirado por {{ exameAtivo.retirado_por || 'Equipe SAP' }}
        </span>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Coluna Esquerda (1/3): Resumo Clínico, Retirada Autenticada + Árvore Hierárquica -->
      <div class="bg-white p-5 rounded-xl shadow-sm border border-slate-200 space-y-4 text-xs">
        <div class="border-b pb-3">
          <div class="flex justify-between items-center">
            <span class="font-mono text-lg font-extrabold text-blue-900">{{ exameAtivo.codigo_sap }}</span>
            <span class="px-2.5 py-0.5 bg-blue-100 text-blue-800 rounded-full font-bold text-[11px]">
              {{ exameAtivo.etapa_atual }}
            </span>
          </div>
          <p class="font-bold text-slate-800 mt-1">{{ exameAtivo.nome_paciente }} (Pront: {{ exameAtivo.prontuario_paciente || 'SUS' }})</p>
          <p class="text-slate-500">Solicitação AGHU: #{{ exameAtivo.codigo_solicitacao }} • {{ exameAtivo.tipo_exame }}</p>
        </div>

        <!-- Bloco de Retirada Autenticada na Recepção e Atribuição na Macroscopia (Reunião 2 págs. 19-20 e 23-24) -->
        <div class="p-3 bg-indigo-50/70 rounded-xl border border-indigo-200 space-y-2">
          <div class="flex justify-between items-center">
            <strong class="text-indigo-950 flex items-center gap-1.5">
              <LockClosedIcon class="w-4 h-4 text-indigo-700 shrink-0" />
              Retirada da Recepção & Atribuição:
            </strong>
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold"
              :class="exameAtivo.retirado_recepcao ? 'bg-emerald-200 text-emerald-900' : 'bg-amber-200 text-amber-900'"
            >
              {{ exameAtivo.retirado_recepcao ? `Retirado por ${exameAtivo.retirado_por}` : 'Não Retirado da Recepção' }}
            </span>
          </div>
          <p class="text-[11px] text-slate-700">
            <strong>Responsável Atribuído (Macro):</strong> {{ exameAtivo.atribuido_para || 'Aguardando divisão (3 Téc. / 6 Res.)' }}
          </p>
          <button
            @click="modalRetiradaAberto = true"
            class="w-full bg-indigo-700 hover:bg-indigo-800 text-white font-bold py-1.5 rounded-lg text-[11px] transition inline-flex items-center justify-center gap-1.5"
          >
            <KeyIcon class="w-3.5 h-3.5 shrink-0" />
            Confirmar Retirada (Login + Senha) / Atribuir Caso
          </button>
        </div>

        <div>
          <strong class="text-slate-500 uppercase block mb-1">Informações Clínicas (AGHU):</strong>
          <p class="p-2.5 bg-slate-50 rounded border border-slate-200 text-slate-700">
            {{ exameAtivo.informacoes_clinicas || 'Sem informações clínicas adicionais.' }}
          </p>
        </div>

        <!-- Árvore Hierárquica com Impressão de Etiquetas ZPL -->
        <div>
          <strong class="text-slate-700 uppercase flex items-center gap-1.5 mb-2">
            <Squares2X2Icon class="w-4 h-4 text-blue-800 shrink-0" />
            Árvore de Subprodutos ({{ exameAtivo.quantidade_amostras }}F / {{ exameAtivo.quantidade_cassetes }}C / {{ exameAtivo.quantidade_blocos }}B / {{ exameAtivo.quantidade_laminas }}L):
          </strong>
          <div class="space-y-2.5 max-h-96 overflow-y-auto pr-1">
            <div v-for="f in exameAtivo.arvore_subprodutos" :key="f.qr_code" class="p-2.5 bg-slate-50 rounded-lg border border-slate-200">
              <div class="flex justify-between items-center font-bold text-slate-900">
                <span class="inline-flex items-center gap-1">
                  <BeakerIcon class="w-3.5 h-3.5 text-blue-700 shrink-0" />
                  Amostra #{{ f.numero_amostra }}: {{ f.descricao_material }}
                </span>
                <button @click="etiquetaModal = { titulo: `Frasco #${f.numero_amostra}`, qr: f.qr_code, zpl: f.zpl }" class="text-[10px] bg-slate-800 text-white px-2 py-0.5 rounded">
                  ZPL
                </button>
              </div>
              <div v-for="c in f.cassetes" :key="c.qr_code" class="mt-1.5 pl-3 border-l-2 border-blue-400 space-y-1">
                <div class="flex justify-between items-center text-indigo-900 font-semibold">
                  <span class="inline-flex items-center gap-1">
                    <ArchiveBoxIcon class="w-3.5 h-3.5 text-indigo-700 shrink-0" />
                    Cassete {{ c.sigla_cassete }} ({{ c.quantidade_fragmentos || '1' }} frag.)
                    <strong v-if="c.coloracao_especial" class="text-purple-700"> [+ {{ c.coloracao_especial.split(' ')[0] }}]</strong>
                  </span>
                  <button @click="etiquetaModal = { titulo: c.codigo_cassete, qr: c.qr_code, zpl: c.zpl }" class="text-[10px] bg-indigo-700 text-white px-2 py-0.5 rounded">
                    ZPL
                  </button>
                </div>
                <div v-for="b in c.blocos" :key="b.qr_code" class="pl-3 border-l-2 border-amber-400 space-y-1">
                  <div class="text-amber-900 font-semibold flex items-center gap-1">
                    <CubeIcon class="w-3.5 h-3.5 text-amber-700 shrink-0" />
                    {{ b.codigo_bloco }} {{ b.arquivado ? `[Arq: ${b.local_arquivo}]` : '' }}
                  </div>
                  <div v-for="l in b.laminas" :key="l.qr_code" class="pl-3 border-l-2 border-emerald-500 flex justify-between items-center text-emerald-900">
                    <span class="inline-flex items-center gap-1">
                      <DocumentCheckIcon class="w-3.5 h-3.5 text-emerald-700 shrink-0" />
                      {{ l.codigo_lamina }} ({{ l.tipo_coloracao }})
                    </span>
                    <button @click="etiquetaModal = { titulo: l.codigo_lamina, qr: l.qr_code, zpl: l.zpl }" class="text-[10px] bg-emerald-700 text-white px-2 py-0.5 rounded">
                      ZPL
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Coluna Direita (2/3): Operações da Bancada Selecionada -->
      <div class="lg:col-span-2 space-y-6">

        <!-- =============================================================== -->
        <!-- BANCADA 1.3: MACROSCOPIA (RF013 a RF018 + Reunião 2 págs. 25-35) -->
        <!-- =============================================================== -->
        <div
          v-if="abaSetor === 'MACRO'"
          :class="{ 'opacity-50 pointer-events-none select-none': !retiradaConfirmada }"
          class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-5 text-xs"
        >
          <div class="border-b pb-3 flex flex-wrap justify-between items-center gap-2">
            <div>
              <h2 class="text-base font-extrabold text-blue-900">Bancada de Macroscopia (Técnicos: Biópsias Simples | Residentes: Peças Oncológicas)</h2>
              <p class="text-slate-500">
                Máscaras padronizadas, letras sequenciais automáticas entre amostras (A, B → C) ou subdivisões (B1, B2), fragmentos (1–10 ou Vários) e coloração especial
              </p>
            </div>
          </div>

          <div class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3 items-end">
              <div class="min-w-0">
                <label class="font-bold text-slate-700 block mb-1">1. Selecionar Amostra / Frasco Físico:</label>
                <select v-model="formMacro.frasco_id" class="w-full min-w-0 border border-slate-300 rounded-lg px-3 py-2 bg-white font-semibold">
                  <option v-for="f in exameAtivo.arvore_subprodutos" :key="f.id" :value="f.id">
                    Amostra #{{ f.numero_amostra }} — {{ f.descricao_material }} ({{ f.cassetes?.length || 0 }} cassete[s])
                  </option>
                </select>
              </div>

              <div class="min-w-0">
                <label class="font-bold text-slate-700 block mb-1">2. Máscara Padronizada de Laudo Macroscópico:</label>
                <div class="flex items-center gap-1.5 min-w-0">
                  <select
                    v-model="formMacro.mascara_selecionada"
                    @change="aplicarMascaraMacroscopia"
                    class="flex-1 min-w-0 w-full border border-blue-300 rounded-lg px-3 py-2 bg-blue-50/50 font-semibold text-blue-950"
                  >
                    <option value="">-- Escolher máscara / carimbo padrão --</option>
                    <option v-for="m in catalogos.mascaras_macroscopia" :key="m.id" :value="m.id">
                      {{ m.titulo }}
                    </option>
                  </select>
                  <button
                    type="button"
                    @click="modalNovaMascara = true"
                    class="bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold px-2.5 py-2 rounded-lg shrink-0 whitespace-nowrap"
                    title="Cadastrar nova máscara de macroscopia">
                    + Máscara
                  </button>
                </div>
              </div>
            </div>

            <div>
              <label class="font-bold text-slate-700 block mb-1">
                3. Descrição Macroscópica Concentrada (Ajuste apenas as medidas na máscara — nas demais amostras registra-se "Idem à amostra 1"):
              </label>
              <textarea
                v-model="formMacro.descricao_macroscopica"
                rows="3"
                placeholder="Selecione uma máscara acima ou digite a descrição macroscópica..."
                class="w-full border border-slate-300 rounded-lg p-3"
              ></textarea>
            </div>

            <!-- Configuração dos Cassetes Gerados para a Amostra -->
            <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
              <h3 class="font-bold text-slate-800">4. Especificação dos Cassetes da Amostra</h3>
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label class="font-bold text-slate-700 block mb-1">Nº de Cassetes desta Amostra:</label>
                  <input v-model.number="formMacro.quantidade_cassetes" type="number" min="1" max="26" class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white" />
                </div>

                <div>
                  <label class="font-bold text-slate-700 block mb-1">Qtd. de Fragmentos por Cassete (1–10 ou Vários):</label>
                  <select v-model="formMacro.quantidade_fragmentos" class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white font-semibold">
                    <option v-for="op in catalogos.opcoes_fragmentos" :key="op" :value="op">
                      {{ op }} fragmento(s)
                    </option>
                  </select>
                </div>

                <div>
                  <label class="font-bold text-slate-700 block mb-1">Sigla Custom (Vazio = Sequencial A, B, C...):</label>
                  <input
                    v-model="formMacro.sigla_custom"
                    type="text"
                    placeholder="Ex: B (gera B1, B2...) ou vazio"
                    class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white font-mono"
                  />
                </div>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label class="font-bold text-slate-700 block mb-1">Descrição / Topografia do Cassete (Ex: Base direita, Cordão espermático...):</label>
                  <input
                    v-model="formMacro.descricao_fragmentos"
                    type="text"
                    placeholder="Ex: Base direita / Margem proximal / Tumor e epidídimo..."
                    class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white"
                  />
                </div>

                <div>
                  <label class="font-bold text-purple-900 block mb-1">Coloração Especial no Processamento (Padrão = Somente HE):</label>
                  <select v-model="formMacro.coloracao_especial" class="w-full border border-purple-300 rounded-lg px-3 py-2 bg-purple-50/40 font-semibold text-purple-950">
                    <option v-for="col in catalogos.coloracoes_especiais" :key="col" :value="col">
                      {{ col }}
                    </option>
                  </select>
                </div>
              </div>
            </div>

            <div class="flex flex-wrap gap-3 pt-1">
              <button
                @click="salvarMacroscopiaGerarCassetes"
                class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-5 py-2.5 rounded-xl shadow transition inline-flex items-center gap-1.5">
                <ArchiveBoxIcon class="w-4 h-4 shrink-0" />
                Salvar Macroscopia e Gerar Cassete(s) + Etiquetas QR
              </button>

              <button
                @click="confirmarEnviarCassetesProcessamento"
                :disabled="!exameAtivo.quantidade_cassetes"
                class="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-5 py-2.5 rounded-xl shadow transition disabled:opacity-50 inline-flex items-center gap-1.5">
                <CheckCircleIcon class="w-4 h-4 shrink-0" />
                Confirmar Identidade dos Cassetes e Enviar ao Processamento Técnico
              </button>
            </div>
          </div>
        </div>

        <!-- =============================================================== -->
        <!-- BANCADA: PROCESSAMENTO TÉCNICO                                  -->
        <!-- =============================================================== -->
        <div
          v-if="abaSetor === 'PROC'"
          :class="{ 'opacity-50 pointer-events-none select-none': !retiradaConfirmada }"
          class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-5 text-xs"
        >
          <div class="border-b pb-3">
            <h2 class="text-base font-extrabold text-indigo-900">Bancada de Processamento Técnico (Visão Direta de Cassetes e Colorações)</h2>
            <p class="text-slate-500">
              O técnico visualiza diretamente os cassetes gerados na Macroscopia. Regra padrão: <strong>1 Cassete = 1 Bloco = 1 Lâmina HE</strong> (+ 1 Lâmina Extra automática quando há Coloração Especial como Giemsa/GIM ou Perls/PEROS)
            </p>
          </div>

          <!-- Quadro Direto de Cassetes do Caso (O técnico não precisa abrir o texto do laudo da macroscopia — Reunião 2 pág. 31) -->
          <div class="p-4 bg-indigo-50/60 rounded-xl border border-indigo-200 space-y-2">
            <div class="flex justify-between items-center">
              <h3 class="font-bold text-indigo-950 flex items-center gap-1.5">
                <ArchiveBoxIcon class="w-4 h-4 text-indigo-800 shrink-0" />
                Relação de Cassetes Recebidos da Macroscopia (Total: {{ todosCassetesDoExame.length }} cassete[s]):
              </h3>
              <button
                @click="executarProcessamento('PROCESSAR_CASSETES_PADRAO_1_CLIQUE')"
                class="bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold px-4 py-2 rounded-lg shadow transition inline-flex items-center gap-1.5"
              >
                <CheckCircleIcon class="w-4 h-4 shrink-0" />
                Processar Todos (1 Cassete → Bloco → Lâmina HE + Col. Especial)
              </button>
            </div>

            <div class="overflow-x-auto">
              <table class="w-full text-left border-collapse bg-white rounded-lg overflow-hidden border border-indigo-200">
                <thead>
                  <tr class="bg-indigo-100 text-indigo-950 text-[11px] uppercase">
                    <th class="p-2">Cassete</th>
                    <th class="p-2">Qtd. Fragmentos</th>
                    <th class="p-2">Topografia / Identificação</th>
                    <th class="p-2">Lâminas a Produzir (Coloração)</th>
                    <th class="p-2">Status</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-200">
                  <tr v-for="c in todosCassetesDoExame" :key="c.id">
                    <td class="p-2 font-mono font-extrabold text-indigo-900">{{ c.codigo_cassete }}</td>
                    <td class="p-2 font-bold">{{ c.quantidade_fragmentos || '1' }} frag.</td>
                    <td class="p-2 text-slate-700">{{ c.descricao_fragmentos }}</td>
                    <td class="p-2">
                      <span class="px-2 py-0.5 bg-blue-100 text-blue-900 font-bold rounded">1x HE (Padrão)</span>
                      <span v-if="c.coloracao_especial" class="ml-1 px-2 py-0.5 bg-purple-100 text-purple-900 font-bold rounded">
                        + 1x {{ c.coloracao_especial.split('—')[0] }}
                      </span>
                    </td>
                    <td class="p-2 font-semibold text-emerald-800">{{ c.status_cassete }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Alerta de Pedidos de IHQ / Complementos vindos da Microscopia (RF032) -->
          <div v-if="exameAtivo.complementos && exameAtivo.complementos.length" class="p-4 bg-amber-50 border-l-4 border-amber-500 rounded-lg space-y-1.5">
            <p class="font-bold text-amber-900 flex items-center gap-1.5">
              <ExclamationTriangleIcon class="w-4 h-4 text-amber-700 shrink-0" />
              Pedidos de Imuno-histoquímica / Novos Cortes Originados na Microscopia:
            </p>
            <div v-for="comp in exameAtivo.complementos" :key="comp.id" class="text-amber-950 border-t border-amber-200 pt-1">
              <strong>{{ comp.tipo_pedido }}</strong> (Marcadores: {{ comp.marcadores || 'N/A' }}) — {{ comp.justificativa }}
              • Status: <span class="font-bold">{{ comp.status_pedido }}</span>
            </div>
          </div>

          <!-- Controles Granulares por Etapa (caso o técnico queira registrar individualmente ou inserir lâmina extra) -->
          <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
            <h3 class="font-bold text-slate-800">Adicionar Nova Lâmina / Coloração Extra Manualmente ou Executar Etapa Individual:</h3>
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label class="font-semibold block mb-1">Nº de Lâminas por Bloco:</label>
                <input v-model.number="formProc.quantidade_laminas" type="number" min="1" max="20" class="w-full border rounded px-3 py-1.5 bg-white" />
              </div>
              <div>
                <label class="font-semibold block mb-1">Coloração (Lista Padronizada do Laboratório):</label>
                <select v-model="formProc.tipo_coloracao" class="w-full border rounded px-3 py-1.5 bg-white">
                  <option value="H&E (Hematoxilina-Eosina)">H&E (Hematoxilina-Eosina — Padrão)</option>
                  <option v-for="col in catalogos.coloracoes_especiais.slice(1)" :key="col" :value="col">
                    {{ col }}
                  </option>
                  <option value="Imuno-histoquímica (IHQ)">Imuno-histoquímica (IHQ)</option>
                </select>
              </div>
              <div>
                <label class="font-semibold block mb-1">Anticorpo / Marcador IHQ (Opcional):</label>
                <input v-model="formProc.marcador_ihq" type="text" placeholder="Ex: HER2, p63, Ki-67..." class="w-full border rounded px-3 py-1.5 bg-white" />
              </div>
            </div>
            <p class="text-[11px] text-slate-500">
              Fluxo sequencial: <strong>Iniciar Tecidos → Gerar Blocos → Registrar Corte & Lâminas → Coloração & Liberação → Enviar para Microscopia</strong>
            </p>
            <div class="flex flex-wrap gap-2">
              <button
                @click="executarProcessamento('INICIAR_PROCESSAMENTO')"
                :disabled="todosCassetesDoExame.length === 0"
                class="bg-indigo-700 hover:bg-indigo-800 text-white font-bold px-3 py-2 rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Iniciar Tecidos
              </button>
              <button
                @click="executarProcessamento('GERAR_BLOCOS')"
                :disabled="!procTecidosIniciados"
                class="bg-amber-600 hover:bg-amber-700 text-white font-bold px-3 py-2 rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Gerar Blocos
              </button>
              <button
                @click="executarProcessamento('CORTE_GERAR_LAMINAS')"
                :disabled="!procBlocosGerados"
                class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-3 py-2 rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Registrar Corte & Lâminas
              </button>
              <button
                @click="executarProcessamento('COLORACAO_E_LIBERACAO')"
                :disabled="!procLaminasCortadas"
                class="bg-purple-700 hover:bg-purple-800 text-white font-bold px-3 py-2 rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Coloração & Liberação Técnica
              </button>
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <button
              @click="executarProcessamento('ENVIAR_MICROSCOPIA')"
              :disabled="!procColoracaoLiberada"
              class="bg-emerald-600 hover:bg-emerald-700 text-white font-bold p-3 rounded-xl shadow transition disabled:opacity-40 disabled:cursor-not-allowed inline-flex items-center justify-center gap-1.5">
              <CpuChipIcon class="w-4 h-4 shrink-0" />
              Confirmar Identidade das Lâminas e Enviar para Microscopia
            </button>

            <button
              @click="executarProcessamento('ARQUIVAR_BLOCOS')"
              :disabled="!procBlocosGerados"
              class="bg-slate-800 hover:bg-slate-900 text-white font-bold p-3 rounded-xl transition disabled:opacity-40 disabled:cursor-not-allowed inline-flex items-center justify-center gap-1.5">
              <ArchiveBoxIcon class="w-4 h-4 shrink-0" />
              Confirmar Identidade e Arquivar Blocos de Parafina
            </button>
          </div>
        </div>

        <!-- =============================================================== -->
        <!-- BANCADA: MICROSCOPIA, PAINEL IHQ E LAUDOS                       -->
        <!-- =============================================================== -->
        <div
          v-if="abaSetor === 'MICRO'"
          :class="{ 'opacity-50 pointer-events-none select-none': !retiradaConfirmada }"
          class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-5 text-xs"
        >
          <div class="border-b pb-3 flex flex-wrap justify-between items-center gap-2">
            <div>
              <h2 class="text-base font-extrabold text-purple-900">Microscopia, Quebra-Cabeça de Anticorpos (IHQ) e Liberação Staff</h2>
              <p class="text-slate-500">
                O Residente digita/edita o laudo prévio; a liberação final só é permitida ao <strong>Médico Patologista (Staff)</strong>, registrando o nome de ambos
              </p>
            </div>
            <button
              @click="executarMicroscopia('IDENTIFICAR_LAMINA')"
              class="bg-purple-100 hover:bg-purple-200 text-purple-900 font-bold px-3 py-1.5 rounded-lg border border-purple-300 inline-flex items-center gap-1.5">
              <MagnifyingGlassIcon class="w-4 h-4 shrink-0" />
              Confirmar Identificação da Lâmina no Microscópio
            </button>
          </div>

          <!-- Navegação Sequencial em 3 Níveis na Microscopia -->
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <button
              type="button"
              @click="microEtapa = 1"
              :class="[
                'px-3 py-2.5 rounded-xl border text-left font-bold text-xs transition flex items-center justify-between',
                microEtapa === 1
                  ? 'bg-blue-800 text-white border-blue-900 shadow'
                  : 'bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100'
              ]"
            >
              <span>1. Laudo Prévio & IHQ</span>
              <CheckCircleIcon v-if="microLaudoSalvo" class="w-4 h-4 shrink-0" />
            </button>
            <button
              type="button"
              @click="microEtapa = 2"
              :disabled="!microLaudoSalvo || isResidente"
              :class="[
                'px-3 py-2.5 rounded-xl border text-left font-bold text-xs transition flex items-center justify-between disabled:opacity-40 disabled:cursor-not-allowed',
                microEtapa === 2
                  ? 'bg-indigo-800 text-white border-indigo-900 shadow'
                  : 'bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100'
              ]"
            >
              <span>2. Revisão do Staff</span>
              <LockClosedIcon v-if="!microLaudoSalvo || isResidente" class="w-4 h-4 shrink-0" />
              <CheckCircleIcon v-else-if="microRevisaoAprovada" class="w-4 h-4 shrink-0" />
            </button>
            <button
              type="button"
              @click="microEtapa = 3"
              :disabled="!microRevisaoAprovada || isResidente"
              :class="[
                'px-3 py-2.5 rounded-xl border text-left font-bold text-xs transition flex items-center justify-between disabled:opacity-40 disabled:cursor-not-allowed',
                microEtapa === 3
                  ? 'bg-emerald-700 text-white border-emerald-800 shadow'
                  : 'bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100'
              ]"
            >
              <span>3. Liberação Oficial & Arquivo</span>
              <LockClosedIcon v-if="!microRevisaoAprovada || isResidente" class="w-4 h-4 shrink-0" />
              <CheckCircleIcon v-else-if="exameAtivo.concluido" class="w-4 h-4 shrink-0" />
            </button>
          </div>

          <div v-if="microEtapa === 1" class="space-y-5">
          <!-- Alerta de Devolução para Correção pelo Staff -->
          <div
            v-if="exameAtivo.status_revisao_patologista === 'REPROVADO'"
            class="p-4 bg-rose-50 border-l-4 border-rose-600 rounded-xl text-xs text-rose-950 space-y-1"
          >
            <p class="font-extrabold text-rose-900 flex items-center gap-1.5">
              <ExclamationTriangleIcon class="w-4 h-4 text-rose-700 shrink-0" />
              Laudo Prévio Devolvido para Correção pelo Staff ({{ exameAtivo.patologista_revisor || 'Médico Patologista' }})
            </p>
            <p class="text-rose-800">
              <strong>Observação do Staff:</strong>
              {{ exameAtivo.observacao_revisao || 'Sem observação detalhada — revise o laudo prévio e salve novamente para revisão.' }}
            </p>
          </div>

          <!-- PAINEL QUEBRA-CABEÇA DE ANTICORPOS IMUNO-HISTOQUÍMICOS (Reunião 2 págs. 35-38) -->
          <div class="p-4 bg-indigo-50/70 rounded-xl border border-indigo-200 space-y-3">
            <div class="flex flex-wrap justify-between items-center gap-2">
              <div>
                <h3 class="font-extrabold text-indigo-950 text-sm flex items-center gap-1.5">
                  <Squares2X2Icon class="w-4 h-4 text-indigo-700 shrink-0" />
                  Painel de Reações por Anticorpo — Imuno-histoquímica (Catálogo de Anticorpos HC-UFPE)
                </h3>
                <p class="text-[11px] text-indigo-800">
                  Adicione 1 a 30 anticorpos (ex: HER2, p63, RE, RP, Ki-67) e registre o resultado de cada reação. O laudo permanece aberto se precisar pedir mais anticorpos!
                </p>
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-4 gap-2">
              <select v-model="novoAnticorpo.anticorpo" class="border border-indigo-300 rounded-lg px-2.5 py-1.5 bg-white font-bold">
                <option value="">-- Escolher Anticorpo --</option>
                <option v-for="ac in catalogos.anticorpos_ihq" :key="ac" :value="ac">{{ ac }}</option>
              </select>
              <select v-model="novoAnticorpo.resultado" class="border border-indigo-300 rounded-lg px-2.5 py-1.5 bg-white font-semibold">
                <option value="Positivo">Positivo (+)</option>
                <option value="Positivo Forte (3+)">Positivo Forte (3+)</option>
                <option value="Positivo Fraco / Focal">Positivo Fraco / Focal</option>
                <option value="Positivo em raras células (10%)">Positivo em raras células (10%)</option>
                <option value="Negativo">Negativo (-)</option>
                <option value="Inconclusivo / Indeterminado">Inconclusivo / Indeterminado</option>
              </select>
              <input
                v-model="novoAnticorpo.observacao"
                type="text"
                placeholder="Detalhe (ex: expressão nuclear em 80%, escore 3+...)"
                class="border border-indigo-300 rounded-lg px-2.5 py-1.5 bg-white"
              />
              <button
                type="button"
                @click="adicionarAnticorpoAoPainel"
                class="bg-indigo-700 hover:bg-indigo-800 text-white font-bold px-3 py-1.5 rounded-lg"
              >
                + Adicionar Anticorpo
              </button>
            </div>

            <!-- Lista de Anticorpos Adicionados -->
            <div v-if="painelAnticorpos.length" class="space-y-1.5">
              <div
                v-for="(item, idx) in painelAnticorpos"
                :key="idx"
                class="flex justify-between items-center bg-white px-3 py-1.5 rounded-lg border border-indigo-200"
              >
                <span>
                  <strong class="font-mono text-indigo-950">{{ item.anticorpo }}:</strong>
                  <span
                    class="ml-1.5 font-bold"
                    :class="item.resultado.includes('Positivo') ? 'text-rose-700' : item.resultado.includes('Negativo') ? 'text-emerald-700' : 'text-amber-700'"
                  >
                    {{ item.resultado }}
                  </span>
                  <span v-if="item.observacao" class="text-slate-600 ml-1">({{ item.observacao }})</span>
                </span>
                <button @click="painelAnticorpos.splice(idx, 1)" class="text-rose-600 font-bold hover:underline">Remover</button>
              </div>

              <button
                type="button"
                @click="executarMicroscopia('SALVAR_PAINEL_ANTICORPOS_IHQ')"
                class="bg-indigo-800 hover:bg-indigo-900 text-white font-bold px-4 py-2 rounded-lg mt-2 inline-flex items-center gap-1.5"
              >
                <DocumentCheckIcon class="w-4 h-4 shrink-0" />
                Salvar Reações por Anticorpo e Gerar Parágrafo Padrão da Técnica IHQ
              </button>
            </div>
          </div>

          <!-- Bloco de Referência & Correção Auditada da Macroscopia na Tela de Microscopia (Reunião HC pág. 8) -->
          <div class="p-4 bg-sky-50/70 rounded-xl border border-sky-200 space-y-2.5">
            <div class="flex flex-wrap justify-between items-center gap-2">
              <h3 class="font-bold text-sky-950 flex items-center gap-1.5">
                <CpuChipIcon class="w-4 h-4 text-sky-800 shrink-0" />
                Laudo da Macroscopia (Conferência com as Lâminas & Correção Auditada)
              </h3>
              <span class="text-[11px] text-sky-800">
                Edições feitas aqui gravam automaticamente <strong>quem editou, texto anterior e data/hora</strong> no log.
              </span>
            </div>
            <div v-if="exameAtivo.frascos && exameAtivo.frascos.length" class="space-y-2">
              <div
                v-for="fr in exameAtivo.frascos"
                :key="fr.id"
                class="bg-white border border-sky-200 rounded-lg p-3 space-y-2"
              >
                <div class="flex flex-wrap justify-between items-center gap-2">
                  <span class="font-bold text-slate-800">
                    Frasco #{{ fr.numero_amostra }} — {{ fr.descricao_material }}
                  </span>
                  <button
                    v-if="frascoEditandoMacroId !== fr.id"
                    type="button"
                    @click="iniciarEdicaoMacroNaMicro(fr)"
                    class="text-[11px] bg-sky-100 hover:bg-sky-200 text-sky-900 font-bold px-2.5 py-1 rounded-md border border-sky-300 inline-flex items-center gap-1"
                  >
                    <PencilSquareIcon class="w-3.5 h-3.5 shrink-0" />
                    Corrigir Macroscopia
                  </button>
                </div>
                <p v-if="frascoEditandoMacroId !== fr.id" class="text-slate-700 whitespace-pre-wrap text-xs bg-slate-50 p-2 rounded border border-slate-100">
                  {{ fr.descricao_macroscopica || 'Nenhuma descrição macroscópica registrada ainda para este frasco.' }}
                </p>
                <div v-else class="space-y-2">
                  <textarea
                    v-model="textoMacroCorrigido"
                    rows="3"
                    class="w-full border border-sky-400 rounded-lg p-2 bg-white text-xs"
                    placeholder="Edite o texto da macroscopia..."
                  ></textarea>
                  <div class="flex gap-2">
                    <button
                      type="button"
                      @click="salvarCorrecaoMacroNaMicro(fr.id)"
                      class="bg-sky-700 hover:bg-sky-800 text-white font-bold px-3 py-1.5 rounded-lg text-xs inline-flex items-center gap-1"
                    >
                      <CheckCircleIcon class="w-3.5 h-3.5 shrink-0" />
                      Salvar Correção (Registrar no Log)
                    </button>
                    <button
                      type="button"
                      @click="frascoEditandoMacroId = null"
                      class="bg-slate-200 hover:bg-slate-300 text-slate-700 font-bold px-3 py-1.5 rounded-lg text-xs"
                    >
                      Cancelar
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Bloco do Residente / Staff: Elaboração de Laudo Prévio (RF034) -->
          <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
            <div class="flex flex-wrap justify-between items-center">
              <h3 class="font-bold text-slate-800">1. Elaboração / Edição do Laudo Prévio (Residente & Staff)</h3>
              <span class="text-[11px] text-slate-500">
                Residente do caso: <strong>{{ exameAtivo.residente_responsavel || 'Não registrado' }}</strong> •
                Staff Revisor: <strong>{{ exameAtivo.patologista_revisor || 'Aguardando Staff' }}</strong>
              </span>
            </div>
            <div class="grid grid-cols-1 gap-3">
              <div>
                <label class="font-semibold block mb-1">Conclusão Diagnóstica / Perfil Preditivo-Prognóstico:</label>
                <input
                  v-model="formMicro.diagnostico_associado"
                  type="text"
                  placeholder="Ex: Adenocarcinoma invasivo / Linfoma Não-Hodgkin B / Perfil preditivo HER2 positivo..."
                  class="w-full border rounded-lg px-3 py-2 bg-white"
                />
              </div>
              <div>
                <label class="font-semibold block mb-1">Texto do Laudo Microscópico / Imuno-histoquímico:</label>
                <textarea
                  v-model="formMicro.laudo_previo"
                  rows="4"
                  placeholder="Descreva os achados microscópicos ou utilize o Painel de Anticorpos acima para gerar o texto padrão..."
                  class="w-full border rounded-lg p-3 bg-white"
                ></textarea>
              </div>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button
                @click="executarMicroscopia('SALVAR_LAUDO_PREVIO')"
                class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-4 py-2 rounded-lg transition inline-flex items-center gap-1.5">
                <DocumentCheckIcon class="w-4 h-4 shrink-0" />
                Salvar Laudo Prévio e Avançar para Revisão
              </button>
              <button
                v-if="microLaudoSalvo && !isResidente"
                type="button"
                @click="microEtapa = 2"
                class="bg-indigo-100 hover:bg-indigo-200 text-indigo-900 font-bold px-3.5 py-2 rounded-lg border border-indigo-300"
              >
                Ir para Revisão do Staff →
              </button>
            </div>
          </div>
          </div>

          <!-- ETAPA 2: Revisão da Preceptoria / Staff -->
          <div v-if="microEtapa === 2" class="space-y-4">
            <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-slate-800">Resumo do Laudo Prévio para Revisão</span>
                <button
                  type="button"
                  @click="microEtapa = 1"
                  class="px-3 py-1 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-slate-700 font-bold text-xs"
                >
                  ← Voltar e Editar Laudo Prévio
                </button>
              </div>
              <p class="text-slate-700"><strong>Conclusão Diagnóstica:</strong> {{ formMicro.diagnostico_associado || 'Não informada' }}</p>
              <p class="text-slate-700 whitespace-pre-wrap bg-white p-3 rounded-lg border border-slate-200">{{ formMicro.laudo_previo || 'Sem texto registrado.' }}</p>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
                <h3 class="font-bold text-slate-800">Revisão da Preceptoria / Staff</h3>
                <input
                  v-model="formMicro.observacao_revisao"
                  type="text"
                  placeholder="Observações da correção do Staff..."
                  class="w-full border rounded-lg px-3 py-1.5 bg-white"
                />
                <div class="flex flex-wrap gap-2">
                  <button
                    @click="formMicro.decisao = 'APROVADO'; executarMicroscopia('REVISAR_PATOLOGISTA')"
                    class="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-3 py-1.5 rounded-lg inline-flex items-center gap-1">
                    <HandThumbUpIcon class="w-3.5 h-3.5 shrink-0" />
                    Aprovar Laudo Prévio
                  </button>
                  <button
                    @click="formMicro.decisao = 'REPROVADO'; executarMicroscopia('REVISAR_PATOLOGISTA')"
                    class="bg-rose-600 hover:bg-rose-700 text-white font-bold px-3 py-1.5 rounded-lg inline-flex items-center gap-1">
                    <HandThumbDownIcon class="w-3.5 h-3.5 shrink-0" />
                    Devolver p/ Correção
                  </button>
                </div>
              </div>

              <div class="p-4 bg-amber-50/70 rounded-xl border border-amber-200 space-y-2.5">
                <h3 class="font-bold text-amber-950">Solicitar Mais Reações IHQ ou Novos Cortes</h3>
                <select v-model="formMicro.tipo_pedido" class="w-full border rounded-lg px-2.5 py-1.5 bg-white">
                  <option value="IHQ">IHQ — Solicitar Imuno-histoquímica (90% pedida pelo Patologista)</option>
                  <option value="NOVO_CORTE">Novo Corte / Mais Reações no Mesmo Bloco</option>
                  <option value="COLORACAO_ESPECIAL">Coloração Especial (Giemsa, Perls, PAS, Ziehl)</option>
                  <option value="REVISAO_MACRO">Revisão de Peça na Macroscopia</option>
                </select>
                <input
                  v-model="formMicro.marcadores"
                  type="text"
                  placeholder="Anticorpos / Coloração solicitada (ex: +3 anticorpos: CD20, CD3, BCL2)..."
                  class="w-full border rounded-lg px-2.5 py-1.5 bg-white"
                />
                <button
                  @click="executarMicroscopia('SOLICITAR_COMPLEMENTO')"
                  class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold py-1.5 rounded-lg inline-flex items-center justify-center gap-1.5">
                  <ArrowPathIcon class="w-4 h-4 shrink-0" />
                  Enviar Pedido para o Laboratório Técnico
                </button>
              </div>
            </div>
          </div>

          <!-- ETAPA 3: Liberação Oficial pelo Staff (Patologista) -->
          <div v-if="microEtapa === 3" class="space-y-4">
            <div class="flex flex-wrap items-center justify-between gap-2 bg-slate-50 px-4 py-2.5 rounded-xl border border-slate-200">
              <span class="font-semibold text-slate-700">Laudo prévio aprovado pelo Staff — pronto para liberação oficial e arquivo.</span>
              <button
                type="button"
                @click="microEtapa = 2"
                class="px-3 py-1 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-slate-700 font-bold text-xs"
              >
                ← Voltar para Revisão
              </button>
            </div>
            <div class="p-4 bg-emerald-50 rounded-xl border border-emerald-300 space-y-2">
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 class="font-bold text-emerald-950">
                    Liberação Oficial pelo Staff (Patologista) — HP e IHQ Independentes
                  </h3>
                <p class="text-[11px] text-emerald-800">
                  O laudo sai com o nome do <strong>Staff Patologista</strong> e do <strong>Residente</strong> que atuou no caso. O Histopatológico e a Imuno-histoquímica podem ser liberados de forma independente.
                </p>
              </div>
              <div class="flex flex-wrap gap-2">
                <button
                  @click="tentarAbrirModalLiberacao"
                  class="bg-emerald-700 hover:bg-emerald-800 text-white font-bold px-4 py-2 rounded-lg shadow inline-flex items-center gap-1.5">
                  <CheckCircleIcon class="w-4 h-4 shrink-0" />
                  Liberar Laudo Oficial (Exclusivo Staff)
                </button>
                <button
                  type="button"
                  @click="copiarLaudoParaAGHU"
                  class="bg-indigo-700 hover:bg-indigo-800 text-white font-bold px-3.5 py-2 rounded-lg shadow inline-flex items-center gap-1.5">
                  <ClipboardDocumentListIcon class="w-4 h-4 shrink-0" />
                  Copiar Laudo p/ AGHU (Ctrl+V)
                </button>
                <button
                  type="button"
                  @click="modalLaudoPDFAberto = true"
                  class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-3.5 py-2 rounded-lg shadow inline-flex items-center gap-1.5">
                  <PrinterIcon class="w-4 h-4 shrink-0" />
                  Exportar Laudo Oficial (PDF)
                </button>
                <button
                  @click="executarMicroscopia('ARQUIVAR_LAMINAS')"
                  class="bg-slate-800 hover:bg-slate-900 text-white font-bold px-4 py-2 rounded-lg inline-flex items-center gap-1.5">
                  <ArchiveBoxIcon class="w-4 h-4 shrink-0" />
                  Arquivar Lâminas
                </button>
                <button
                  v-if="exameAtivo.requer_siscan && !exameAtivo.siscan_lancado"
                  @click="executarMicroscopia('REGISTRAR_SISCAN')"
                  class="bg-pink-700 hover:bg-pink-800 text-white font-bold px-4 py-2 rounded-lg inline-flex items-center gap-1.5">
                  <ShieldCheckIcon class="w-4 h-4 shrink-0" />
                  Confirmar SISCAN
                </button>
                <button
                  @click="modalCancelarExame = true"
                  class="bg-rose-100 hover:bg-rose-200 text-rose-800 border border-rose-300 font-bold px-3 py-2 rounded-lg inline-flex items-center gap-1.5">
                  <NoSymbolIcon class="w-4 h-4 shrink-0" />
                  Cancelar Exame na Área Executora
                </button>
              </div>
            </div>
          </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MODAL: EXPORTAÇÃO / IMPRESSÃO DE LAUDO OFICIAL EM PDF PARA ANEXAR NO AGHU (Reunião HC págs. 8-9) -->
    <div v-if="modalLaudoPDFAberto && exameAtivo" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-start border-b-2 border-slate-800 pb-3">
          <div>
            <p class="text-[10px] font-bold uppercase tracking-wider text-slate-500">HOSPITAL DAS CLÍNICAS DA UFPE / EBSERH</p>
            <h3 class="text-base font-extrabold text-slate-900">
              LAUDO ANATOMOPATOLÓGICO OFICIAL — {{ exameAtivo.codigo_sap }}
            </h3>
            <p class="text-[11px] text-slate-600">
              Solicitação AGHU: <strong>#{{ exameAtivo.codigo_solicitacao }}</strong> • Tipo: <strong>{{ exameAtivo.tipo_exame }}</strong>
            </p>
          </div>
          <button @click="modalLaudoPDFAberto = false" class="text-lg font-bold text-slate-400 print:hidden">✕</button>
        </div>

        <div class="grid grid-cols-2 gap-2 bg-slate-50 p-3 rounded-lg border border-slate-200">
          <div><strong>Paciente:</strong> {{ exameAtivo.nome_paciente }}</div>
          <div><strong>Prontuário:</strong> {{ exameAtivo.prontuario_paciente || 'N/I' }}</div>
          <div><strong>Origem / Unidade:</strong> {{ exameAtivo.origem_unidade || 'HC-UFPE' }}</div>
          <div><strong>Status do Laudo:</strong> {{ exameAtivo.status_exame }}</div>
        </div>

        <div class="space-y-2">
          <h4 class="font-bold uppercase text-slate-800 border-b pb-1">1. Material Recebido &amp; Exame Macroscópico</h4>
          <div v-for="fr in exameAtivo.frascos || []" :key="fr.id" class="p-2 bg-slate-50 rounded border border-slate-200">
            <p class="font-bold text-slate-800">Amostra #{{ fr.numero_amostra }} — {{ fr.descricao_material }}</p>
            <p class="text-slate-700 whitespace-pre-wrap mt-1">{{ fr.descricao_macroscopica || 'Sem descrição macroscópica.' }}</p>
          </div>
        </div>

        <div class="space-y-1.5">
          <h4 class="font-bold uppercase text-slate-800 border-b pb-1">2. Exame Microscópico / Imuno-histoquímica</h4>
          <p class="text-slate-800 whitespace-pre-wrap p-2 bg-slate-50 rounded border border-slate-200">
            {{ formMicro.laudo_previo || exameAtivo.laudo_previo_residente || 'Laudo microscópico em elaboração.' }}
          </p>
        </div>

        <div class="space-y-1.5">
          <h4 class="font-bold uppercase text-slate-800 border-b pb-1">3. Conclusão Diagnóstica</h4>
          <p class="text-slate-900 font-semibold p-2 bg-emerald-50 rounded border border-emerald-200">
            {{ formMicro.diagnostico_associado || exameAtivo.diagnostico_associado || 'Aguardando conclusão diagnóstica.' }}
          </p>
        </div>

        <div class="pt-3 border-t border-slate-200 text-[11px] text-slate-600 flex flex-wrap justify-between gap-2">
          <span><strong>Médico Residente:</strong> {{ exameAtivo.residente_responsavel || 'N/A' }}</span>
          <span><strong>Médico Patologista (Staff):</strong> {{ exameAtivo.patologista_revisor || operadorLogado }}</span>
        </div>

        <div class="flex flex-wrap justify-end gap-2 pt-3 border-t print:hidden">
          <button
            type="button"
            @click="copiarLaudoParaAGHU"
            class="bg-indigo-700 hover:bg-indigo-800 text-white font-bold px-4 py-2 rounded-lg inline-flex items-center gap-1.5"
          >
            <ClipboardDocumentListIcon class="w-4 h-4 shrink-0" />
            Copiar Texto (Colar no AGHU)
          </button>
          <button
            type="button"
            @click="imprimirJanela"
            class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-4 py-2 rounded-lg inline-flex items-center gap-1.5"
          >
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Salvar em PDF / Imprimir (Anexar no AGHU)
          </button>
          <button
            type="button"
            @click="modalLaudoPDFAberto = false"
            class="bg-slate-200 hover:bg-slate-300 text-slate-700 font-bold px-4 py-2 rounded-lg"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL: AUTENTICAR RETIRADA NA RECEPÇÃO (LOGIN + SENHA DO TÉCNICO) & ATRIBUIR CASO (Reunião 2 págs. 19-20 e 23-24) -->
    <div v-if="modalRetiradaAberto && exameAtivo" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b pb-2">
          <h3 class="text-base font-extrabold text-indigo-900 flex items-center gap-1.5">
            <LockClosedIcon class="w-5 h-5 text-indigo-700 shrink-0" />
            Retirada Autenticada & Atribuição ({{ exameAtivo.codigo_sap }})
          </h3>
          <button @click="modalRetiradaAberto = false" class="text-lg font-bold text-slate-400">✕</button>
        </div>
        <p class="text-slate-600">
          Substitui o caderno de protocolo físico: mesmo que o computador da recepção esteja aberto no login do recepcionista, o técnico/residente confirma com <strong>seu login e senha</strong> que retirou o frasco.
        </p>

        <div class="space-y-3">
          <div>
            <label class="font-bold text-slate-700 block mb-1">1. Profissional que Está Retirando na Recepção (Login):</label>
            <select v-model="formRetirada.login_tecnico" class="w-full border rounded-lg px-3 py-2 bg-white font-semibold">
              <option v-for="prof in catalogos.equipe_macroscopia" :key="prof.login" :value="prof.login">
                {{ prof.login }} — {{ prof.nome }}
              </option>
            </select>
          </div>
          <div>
            <label class="font-bold text-slate-700 block mb-1">2. Senha Corporativa para Assinar a Retirada:</label>
            <input
              v-model="formRetirada.senha_tecnico"
              type="password"
              placeholder="Digite sua senha para confirmar a retirada..."
              class="w-full border rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label class="font-bold text-slate-700 block mb-1">3. Atribuir Análise Macroscópica para (Divisão entre os 9 Profissionais):</label>
            <select v-model="formRetirada.atribuido_para" class="w-full border rounded-lg px-3 py-2 bg-white font-semibold">
              <option v-for="prof in catalogos.equipe_macroscopia" :key="prof.login" :value="prof.login">
                {{ prof.nome }}
              </option>
            </select>
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-2">
          <button @click="modalRetiradaAberto = false" class="px-4 py-2 bg-slate-200 rounded-lg font-semibold">Cancelar</button>
          <button @click="confirmarRetiradaAtribuicao" class="px-5 py-2 bg-indigo-700 hover:bg-indigo-800 text-white rounded-lg font-bold inline-flex items-center gap-1.5">
            <CheckCircleIcon class="w-4 h-4 shrink-0" />
            Autenticar Retirada e Atribuir
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL: CADASTRAR NOVA MÁSCARA DE MACROSCOPIA (Reunião 2 pág. 29-30) -->
    <div v-if="modalNovaMascara" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4 text-xs">
        <h3 class="text-base font-extrabold text-blue-900">+ Cadastrar Nova Máscara de Macroscopia</h3>

        <div class="p-3 bg-blue-50/70 border border-blue-200 rounded-xl space-y-1.5">
          <label class="font-bold text-blue-950 block">Importar de PDF (opcional — extrai o texto para a máscara):</label>
          <input
            type="file"
            accept="application/pdf,.pdf"
            @change="importarMascaraDePDF"
            :disabled="extraindoPdfMascara"
            class="w-full text-xs file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:font-bold file:bg-blue-700 file:text-white hover:file:bg-blue-800 cursor-pointer"
          />
          <p v-if="extraindoPdfMascara" class="text-blue-700 font-semibold">Lendo PDF e traduzindo para máscara...</p>
          <p v-if="erroPdfMascara" class="text-rose-700 font-semibold">{{ erroPdfMascara }}</p>
        </div>

        <div>
          <label class="font-bold block mb-1">Título da Máscara (Ex: Biópsia de Pele / Vesícula Biliar):</label>
          <input v-model="novaMascara.titulo" type="text" class="w-full border rounded-lg px-3 py-2" />
        </div>
        <div>
          <label class="font-bold block mb-1">Texto Padrão do Carimbo Macroscópico:</label>
          <textarea v-model="novaMascara.texto" rows="4" class="w-full border rounded-lg p-2.5"></textarea>
        </div>
        <div class="flex justify-end gap-2">
          <button @click="modalNovaMascara = false" class="px-4 py-2 bg-slate-200 rounded-lg font-semibold">Cancelar</button>
          <button @click="adicionarNovaMascaraLocal" class="px-4 py-2 bg-blue-700 text-white rounded-lg font-bold">Salvar Máscara</button>
        </div>
      </div>
    </div>

    <!-- MODAL DE CONFIRMAÇÃO EXPLÍCITA DE LIBERAÇÃO PELO STAFF (RNF009 + Reunião 2 págs. 10-11) -->
    <div v-if="modalConfirmarLiberacao && exameAtivo" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4 text-xs">
        <h3 class="text-base font-extrabold text-emerald-900 flex items-center gap-1.5">
          <ExclamationTriangleIcon class="w-5 h-5 text-emerald-700 shrink-0" />
          Confirmação de Liberação pelo Staff
        </h3>
        <p class="text-slate-700 leading-relaxed">
          Você confirma, como <strong>Médico Patologista (Staff: {{ operadorLogado }})</strong>, a revisão e liberação oficial do exame <strong>{{ exameAtivo.codigo_sap }}</strong> (Residente associado: <strong>{{ exameAtivo.residente_responsavel || 'N/A' }}</strong>)?
        </p>
        <div class="flex justify-end gap-2 pt-2">
          <button @click="modalConfirmarLiberacao = false" class="px-4 py-2 bg-slate-200 rounded-lg font-semibold">Voltar</button>
          <button @click="modalConfirmarLiberacao = false; executarMicroscopia('LIBERAR_EXAME')" class="px-5 py-2 bg-emerald-700 text-white rounded-lg font-bold">
            Sim, Liberar Laudo Oficial
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL DE CANCELAMENTO NA ÁREA EXECUTORA -->
    <div v-if="modalCancelarExame && exameAtivo" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4 text-xs">
        <h3 class="text-base font-extrabold text-rose-900 flex items-center gap-1.5">
          <NoSymbolIcon class="w-5 h-5 text-rose-700 shrink-0" />
          Cancelar Exame na Área Executora ({{ exameAtivo.codigo_sap }})
        </h3>
        <p class="text-slate-600">
          Como o exame já ingressou na área executora, o cancelamento encerra o código <strong>{{ exameAtivo.codigo_sap }}</strong> (mantendo o histórico) e exige nova solicitação caso o material seja reenviado.
        </p>
        <textarea
          v-model="formMicro.motivo_cancelamento"
          rows="2"
          placeholder="Informe o motivo do cancelamento na área executora..."
          class="w-full border border-rose-300 rounded-lg p-2.5"
        ></textarea>
        <div class="flex justify-end gap-2">
          <button @click="modalCancelarExame = false" class="px-4 py-2 bg-slate-200 rounded-lg font-semibold">Voltar</button>
          <button @click="modalCancelarExame = false; executarMicroscopia('CANCELAR_EXAME')" class="px-5 py-2 bg-rose-700 text-white rounded-lg font-bold">
            Confirmar Cancelamento
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL DE IMPRESSÃO TÉRMICA ZPL -->
    <div v-if="etiquetaModal" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b pb-2">
          <h3 class="text-base font-bold text-slate-800 flex items-center gap-1.5">
            <PrinterIcon class="w-5 h-5 text-slate-700 shrink-0" />
            Etiqueta Térmica QR Code — {{ etiquetaModal.titulo }}
          </h3>
          <button @click="etiquetaModal = null" class="text-lg font-bold text-slate-400">✕</button>
        </div>
        <p class="font-mono text-slate-700">QR Code: <strong>{{ etiquetaModal.qr }}</strong></p>
        <pre class="bg-slate-900 text-emerald-400 p-3 rounded-lg font-mono text-[11px] overflow-x-auto">{{ etiquetaModal.zpl }}</pre>
        <div class="flex justify-end gap-2">
          <button @click="imprimirJanela" class="bg-blue-700 text-white px-4 py-2 rounded-lg font-bold inline-flex items-center gap-1.5">
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Imprimir na Zebra/Argox
          </button>
          <button @click="etiquetaModal = null" class="bg-slate-200 px-4 py-2 rounded-lg font-semibold">Fechar</button>
        </div>
      </div>
    </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'
import {
  ArchiveBoxIcon,
  ArrowPathIcon,
  BeakerIcon,
  CheckCircleIcon,
  ClipboardDocumentListIcon,
  CpuChipIcon,
  CubeIcon,
  DocumentCheckIcon,
  ExclamationTriangleIcon,
  HandThumbDownIcon,
  HandThumbUpIcon,
  KeyIcon,
  LockClosedIcon,
  MagnifyingGlassIcon,
  NoSymbolIcon,
  PencilSquareIcon,
  PrinterIcon,
  QrCodeIcon,
  ScissorsIcon,
  ShieldCheckIcon,
  Squares2X2Icon
} from '@heroicons/vue/24/outline'

const authStore = useAuthStore()
const abaSetor = ref<'MACRO' | 'PROC' | 'MICRO'>('MACRO')
const microEtapa = ref<1 | 2 | 3>(1)
const perfilAtivo = ref(
  authStore.isAuthenticated && !authStore.isAdmin && authStore.perfilSap !== 'Visitante (Modo Demo)'
    ? authStore.perfilSap
    : 'Médico Patologista'
)
const operadorLogado = ref(
  authStore.isAuthenticated && authStore.user?.username
    ? authStore.user.username
    : 'patologista.staff'
)
const codigoBipado = ref('')
const filtroProfissional = ref('')
const filaRecebidos = ref<any[]>([])
const exameAtivo = ref<any>(null)
const mensagemSucesso = ref('')
const mensagemErro = ref('')
const etiquetaModal = ref<any>(null)
const modalConfirmarLiberacao = ref(false)
const modalCancelarExame = ref(false)
const modalRetiradaAberto = ref(false)
const modalNovaMascara = ref(false)

const catalogos = ref<any>({
  mascaras_macroscopia: [],
  coloracoes_especiais: ['Nenhuma (Somente HE Padrão — 1 lâmina por cassete)'],
  anticorpos_ihq: ['HER2', 'p63', 'RE (Receptor de Estrógeno)', 'RP (Receptor de Progesterona)', 'Ki-67'],
  equipe_macroscopia: [],
  opcoes_fragmentos: ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'Vários (>10 fragmentos)']
})

const novaMascara = ref({ titulo: '', texto: '' })
const extraindoPdfMascara = ref(false)
const erroPdfMascara = ref('')

const retiradaConfirmada = computed(() => {
  if (!exameAtivo.value) return false
  return Boolean(
    exameAtivo.value.retirado_recepcao ||
    (exameAtivo.value.quantidade_cassetes || 0) > 0 ||
    (exameAtivo.value.quantidade_blocos || 0) > 0 ||
    (exameAtivo.value.quantidade_laminas || 0) > 0
  )
})

const formRetirada = ref({
  login_tecnico: 'tecnico.macro1',
  senha_tecnico: '123456',
  atribuido_para: 'tecnico.macro1'
})

const formMacro = ref({
  frasco_id: 0,
  mascara_selecionada: '',
  descricao_macroscopica: '',
  quantidade_cassetes: 1,
  quantidade_fragmentos: '3',
  coloracao_especial: 'Nenhuma (Somente HE Padrão — 1 lâmina por cassete)',
  sigla_custom: '',
  descricao_fragmentos: 'Fragmentos representativos em totalidade'
})

const formProc = ref({
  quantidade_blocos: 1,
  quantidade_laminas: 1,
  tipo_coloracao: 'H&E (Hematoxilina-Eosina)',
  marcador_ihq: ''
})

const painelAnticorpos = ref<Array<{ anticorpo: string; resultado: string; observacao: string }>>([])
const novoAnticorpo = ref({
  anticorpo: 'HER2',
  resultado: 'Positivo Forte (3+)',
  observacao: ''
})

const formMicro = ref({
  laudo_previo: '',
  diagnostico_associado: '',
  decisao: 'APROVADO',
  observacao_revisao: '',
  tipo_pedido: 'IHQ',
  marcadores: 'Ki-67, RE, RP, HER2',
  justificativa: 'Elucidação diagnóstica complementar solicitada pela preceptoria',
  motivo_cancelamento: ''
})

const parseDataRecebimentoMs = (valor?: string): number => {
  if (!valor) return Number.MAX_SAFE_INTEGER
  const m = valor.match(/^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(\d{2}):(\d{2}))?/)
  if (m) {
    const [, dd, mm, yyyy, hh = '00', min = '00'] = m
    return new Date(Number(yyyy), Number(mm) - 1, Number(dd), Number(hh), Number(min)).getTime()
  }
  const ts = Date.parse(valor)
  return Number.isNaN(ts) ? Number.MAX_SAFE_INTEGER : ts
}

const filaFiltradaPorProfissional = computed(() => {
  const porSetor = filaRecebidos.value.filter((e: any) => {
    const etapa = e.etapa_atual || ''
    if (abaSetor.value === 'MACRO') return etapa === 'Macroscopia' || etapa === 'Recepção / Triagem'
    if (abaSetor.value === 'PROC') return etapa === 'Processamento Técnico'
    return etapa === 'Microscopia' || etapa === 'Revisão Patologista' || etapa === 'Concluído / Laudo Liberado'
  })
  const base = !filtroProfissional.value
    ? porSetor
    : porSetor.filter((e: any) => e.atribuido_para === filtroProfissional.value)
  return [...base].sort((a: any, b: any) => {
    const aCO = a.sigla_exame === 'CO' || a.urgente ? 1 : 0
    const bCO = b.sigla_exame === 'CO' || b.urgente ? 1 : 0
    if (bCO !== aCO) return bCO - aCO

    const aPend = !a.retirado_recepcao ? 1 : 0
    const bPend = !b.retirado_recepcao ? 1 : 0
    if (bPend !== aPend) return bPend - aPend

    const diffData = parseDataRecebimentoMs(a.data_recebimento) - parseDataRecebimentoMs(b.data_recebimento)
    if (diffData !== 0) return diffData

    return (a.id ?? Number.MAX_SAFE_INTEGER) - (b.id ?? Number.MAX_SAFE_INTEGER)
  })
})

const todosCassetesDoExame = computed(() => {
  if (!exameAtivo.value?.arvore_subprodutos) return []
  const lista: any[] = []
  for (const f of exameAtivo.value.arvore_subprodutos) {
    for (const c of f.cassetes || []) {
      lista.push(c)
    }
  }
  return lista
})

const todasLaminasDoExame = computed(() => {
  const lista: any[] = []
  for (const c of todosCassetesDoExame.value) {
    for (const b of c.blocos || []) {
      for (const l of b.laminas || []) {
        lista.push(l)
      }
    }
  }
  return lista
})

const procTecidosIniciados = computed(() =>
  todosCassetesDoExame.value.some((c: any) => c.processamento_iniciado) ||
  (exameAtivo.value?.quantidade_blocos || 0) > 0
)

const procBlocosGerados = computed(() => (exameAtivo.value?.quantidade_blocos || 0) > 0)
const procLaminasCortadas = computed(() => (exameAtivo.value?.quantidade_laminas || 0) > 0)
const procColoracaoLiberada = computed(() =>
  todasLaminasDoExame.value.some((l: any) => l.liberada_tecnica)
)

const microLaudoSalvo = computed(() =>
  Boolean(exameAtivo.value?.laudo_previo_residente) ||
  exameAtivo.value?.etapa_atual === 'Revisão Patologista' ||
  exameAtivo.value?.status_revisao_patologista === 'APROVADO' ||
  Boolean(exameAtivo.value?.concluido)
)

const microRevisaoAprovada = computed(() =>
  exameAtivo.value?.status_revisao_patologista === 'APROVADO' ||
  Boolean(exameAtivo.value?.concluido)
)

const podeVerMacro = computed(() => true)
const podeVerProc = computed(() => perfilAtivo.value !== 'Residente')
const podeVerMicro = computed(
  () => perfilAtivo.value !== 'Técnico de Laboratório' && perfilAtivo.value !== 'Macroscopista'
)
const isResidente = computed(() => perfilAtivo.value === 'Residente')

watch(perfilAtivo, () => {
  if ((abaSetor.value === 'PROC' && !podeVerProc.value) || (abaSetor.value === 'MICRO' && !podeVerMicro.value)) {
    abaSetor.value = 'MACRO'
    exameAtivo.value = null
  }
  if (isResidente.value && microEtapa.value > 1) {
    microEtapa.value = 1
  }
})

const carregarCatalogos = async () => {
  try {
    const res = await api.get('/api/sap/catalogos-laboratorio')
    catalogos.value = res.data
    if (res.data.coloracoes_especiais?.length) {
      formMacro.value.coloracao_especial = res.data.coloracoes_especiais[0]
    }
  } catch {
    // ignore
  }
}

const aplicarMascaraMacroscopia = () => {
  const m = catalogos.value.mascaras_macroscopia.find((x: any) => x.id === formMacro.value.mascara_selecionada)
  if (m) {
    formMacro.value.descricao_macroscopica = m.texto
  }
}

const adicionarNovaMascaraLocal = () => {
  if (!novaMascara.value.titulo || !novaMascara.value.texto) return
  const id = `custom_${Date.now()}`
  catalogos.value.mascaras_macroscopia.push({
    id,
    titulo: novaMascara.value.titulo,
    texto: novaMascara.value.texto
  })
  formMacro.value.mascara_selecionada = id
  formMacro.value.descricao_macroscopica = novaMascara.value.texto
  novaMascara.value = { titulo: '', texto: '' }
  erroPdfMascara.value = ''
  modalNovaMascara.value = false
}

const importarMascaraDePDF = async (ev: Event) => {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  erroPdfMascara.value = ''
  extraindoPdfMascara.value = true
  try {
    const formData = new FormData()
    formData.append('arquivo', file)
    const res = await api.post('/api/sap/macroscopia/extrair-mascara-pdf', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    if (!novaMascara.value.titulo.trim() && res.data.titulo) {
      novaMascara.value.titulo = res.data.titulo
    }
    if (res.data.texto) {
      novaMascara.value.texto = res.data.texto
    }
  } catch (err: any) {
    erroPdfMascara.value = err.response?.data?.detail || 'Erro ao traduzir o PDF para máscara.'
  } finally {
    extraindoPdfMascara.value = false
    input.value = ''
  }
}

const adicionarAnticorpoAoPainel = () => {
  if (!novoAnticorpo.value.anticorpo) return
  painelAnticorpos.value.push({
    anticorpo: novoAnticorpo.value.anticorpo,
    resultado: novoAnticorpo.value.resultado,
    observacao: novoAnticorpo.value.observacao
  })
  novoAnticorpo.value.observacao = ''
}

const tentarAbrirModalLiberacao = () => {
  mensagemErro.value = ''
  if (perfilAtivo.value === 'Residente') {
    mensagemErro.value =
      'Bloqueio de Perfil (RBAC): O Residente pode elaborar e salvar o laudo prévio, mas a liberação oficial do laudo só é permitida ao Médico Patologista (Staff).'
    return
  }
  modalConfirmarLiberacao.value = true
}

const confirmarRetiradaAtribuicao = async () => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/macroscopia/retirada-atribuicao', {
      exame_id: exameAtivo.value.id,
      login_tecnico: formRetirada.value.login_tecnico,
      senha_tecnico: formRetirada.value.senha_tecnico,
      atribuido_para: formRetirada.value.atribuido_para
    })
    sincronizarFormularioComExame(res.data.exame)
    mensagemSucesso.value = res.data.mensagem
    modalRetiradaAberto.value = false
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Falha ao autenticar retirada.'
  }
}

const selecionarAbaSetor = (setor: 'MACRO' | 'PROC' | 'MICRO') => {
  abaSetor.value = setor
  exameAtivo.value = null
  mensagemSucesso.value = ''
  mensagemErro.value = ''
}

const voltarParaLista = () => {
  exameAtivo.value = null
  mensagemSucesso.value = ''
  mensagemErro.value = ''
}

const carregarFilaRecebidos = async () => {
  try {
    const res = await api.get('/api/sap/exames', { params: { limite: 50, somente_ativos: false } })
    filaRecebidos.value = (res.data.exames || []).filter((e: any) => e.recebido_no_sap)
  } catch {
    // ignore
  }
}

const sincronizarFormularioComExame = (ex: any) => {
  exameAtivo.value = ex
  if (ex.arvore_subprodutos && ex.arvore_subprodutos.length > 0) {
    formMacro.value.frasco_id = ex.arvore_subprodutos[0].id
  }
  formMacro.value.descricao_macroscopica =
    ex.descricao_macroscopica ||
    `Fragmento residual, irregular, filiforme, elástico, pardacento referente a ${ex.descricao_material}, medindo 1,5 x 0,2 cm.`
  formMicro.value.laudo_previo = ex.laudo_previo_residente || ''
  formMicro.value.diagnostico_associado = ex.diagnostico_associado || ''
  painelAnticorpos.value = Array.isArray(ex.painel_anticorpos) ? [...ex.painel_anticorpos] : []
  if (isResidente.value) {
    microEtapa.value = 1
  } else if (ex.concluido || ex.status_revisao_patologista === 'APROVADO') {
    microEtapa.value = 3
  } else if ((ex.etapa_atual === 'Revisão Patologista' || ex.laudo_previo_residente) && ex.status_revisao_patologista !== 'REPROVADO') {
    microEtapa.value = 2
  } else {
    microEtapa.value = 1
  }
}

const identificarSubproduto = async () => {
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  if (!codigoBipado.value.trim()) return
  try {
    if (abaSetor.value === 'MACRO') {
      const res = await api.post('/api/sap/macroscopia/identificar', {
        codigo: codigoBipado.value.trim(),
        operador: operadorLogado.value
      })
      sincronizarFormularioComExame(res.data.exame)
      mensagemSucesso.value = `Frasco/Exame ${res.data.exame.codigo_sap} identificado na bancada de Macroscopia.`
    } else {
      const res = await api.get(`/api/sap/rastreabilidade/${encodeURIComponent(codigoBipado.value.trim())}`)
      sincronizarFormularioComExame(res.data.exame)
      mensagemSucesso.value = `Item vinculado ao exame ${res.data.exame.codigo_sap} carregado com sucesso.`
    }
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Subproduto não encontrado.'
  }
}

const selecionarExameDaFila = async (codigoSap: string) => {
  if (!codigoSap) return
  codigoBipado.value = codigoSap
  await identificarSubproduto()
}

const salvarMacroscopiaGerarCassetes = async () => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/macroscopia/registrar', {
      exame_id: exameAtivo.value.id,
      frasco_id: formMacro.value.frasco_id,
      mascara_macroscopia: formMacro.value.mascara_selecionada || undefined,
      descricao_macroscopica: formMacro.value.descricao_macroscopica,
      quantidade_cassetes: formMacro.value.quantidade_cassetes,
      quantidade_fragmentos: formMacro.value.quantidade_fragmentos,
      coloracao_especial: formMacro.value.coloracao_especial,
      sigla_custom: formMacro.value.sigla_custom || undefined,
      descricao_fragmentos: formMacro.value.descricao_fragmentos,
      operador: operadorLogado.value
    })
    sincronizarFormularioComExame(res.data.exame)
    mensagemSucesso.value = res.data.mensagem
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Erro ao salvar macroscopia.'
  }
}

const confirmarEnviarCassetesProcessamento = async () => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/macroscopia/enviar-processamento', {
      exame_id: exameAtivo.value.id,
      operador: operadorLogado.value
    })
    sincronizarFormularioComExame(res.data.exame)
    mensagemSucesso.value = res.data.mensagem
    abaSetor.value = 'PROC'
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Erro ao enviar cassetes.'
  }
}

const executarProcessamento = async (acao: string) => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/processamento/executar', {
      exame_id: exameAtivo.value.id,
      acao_processamento: acao,
      quantidade_blocos: formProc.value.quantidade_blocos,
      quantidade_laminas: formProc.value.quantidade_laminas,
      tipo_coloracao: formProc.value.tipo_coloracao,
      marcador_ihq: formProc.value.marcador_ihq || undefined,
      operador: operadorLogado.value
    })
    sincronizarFormularioComExame(res.data.exame)
    mensagemSucesso.value = res.data.mensagem
    if (acao === 'ENVIAR_MICROSCOPIA') {
      abaSetor.value = 'MICRO'
    }
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Erro no Processamento Técnico.'
  }
}

const executarMicroscopia = async (acao: string) => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/microscopia/executar', {
      exame_id: exameAtivo.value.id,
      acao_microscopia: acao,
      laudo_previo: formMicro.value.laudo_previo,
      diagnostico_associado: formMicro.value.diagnostico_associado,
      painel_anticorpos: painelAnticorpos.value,
      decisao: formMicro.value.decisao,
      observacao_revisao: formMicro.value.observacao_revisao,
      tipo_pedido: formMicro.value.tipo_pedido,
      marcadores: formMicro.value.marcadores,
      justificativa: formMicro.value.justificativa,
      motivo_cancelamento: formMicro.value.motivo_cancelamento,
      perfil: perfilAtivo.value,
      operador: operadorLogado.value
    })
    sincronizarFormularioComExame(res.data.exame)
    mensagemSucesso.value = res.data.mensagem
    if (acao === 'SALVAR_LAUDO_PREVIO' && !isResidente.value) {
      microEtapa.value = 2
    } else if (acao === 'REVISAR_PATOLOGISTA') {
      microEtapa.value = formMicro.value.decisao === 'APROVADO' ? 3 : 1
    }
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Erro na operação de Microscopia.'
  }
}

const frascoEditandoMacroId = ref<number | null>(null)
const textoMacroCorrigido = ref<string>('')
const modalLaudoPDFAberto = ref<boolean>(false)

const iniciarEdicaoMacroNaMicro = (frasco: any) => {
  frascoEditandoMacroId.value = frasco.id
  textoMacroCorrigido.value = frasco.descricao_macroscopica || ''
}

const salvarCorrecaoMacroNaMicro = async (frascoId: number) => {
  if (!exameAtivo.value) return
  mensagemErro.value = ''
  mensagemSucesso.value = ''
  try {
    const res = await api.post('/api/sap/microscopia/executar', {
      exame_id: exameAtivo.value.id,
      acao_microscopia: 'CORRIGIR_MACROSCOPIA',
      frasco_id: frascoId,
      descricao_macroscopica: textoMacroCorrigido.value,
      perfil: perfilAtivo.value,
      operador: operadorLogado.value
    })
    sincronizarFormularioComExame(res.data.exame)
    frascoEditandoMacroId.value = null
    mensagemSucesso.value = 'Macroscopia corrigida e registrada na trilha de auditoria!'
    await carregarFilaRecebidos()
  } catch (err: any) {
    mensagemErro.value = err.response?.data?.detail || 'Erro ao corrigir macroscopia.'
  }
}

const copiarLaudoParaAGHU = async () => {
  if (!exameAtivo.value) return
  const macros = (exameAtivo.value.frascos || [])
    .map((f: any) => `Amostra #${f.numero_amostra} (${f.descricao_material}): ${f.descricao_macroscopica || 'Sem descrição'}`)
    .join('\n')
  const texto = [
    `SERVIÇO DE ANATOMIA PATOLÓGICA — HC-UFPE / EBSERH`,
    `Exame: ${exameAtivo.value.codigo_sap} | Solicitação AGHU: #${exameAtivo.value.codigo_solicitacao}`,
    `Paciente: ${exameAtivo.value.nome_paciente} | Prontuário: ${exameAtivo.value.prontuario_paciente || 'N/I'}`,
    ``,
    `MACROSCOPIA:`,
    macros || 'Não informada.',
    ``,
    `MICROSCOPIA / IMUNO-HISTOQUÍMICA:`,
    formMicro.value.laudo_previo || exameAtivo.value.laudo_previo_residente || 'Não informado.',
    ``,
    `CONCLUSÃO DIAGNÓSTICA:`,
    formMicro.value.diagnostico_associado || exameAtivo.value.diagnostico_associado || 'Em elaboração.'
  ].join('\n')

  try {
    await navigator.clipboard.writeText(texto)
    mensagemSucesso.value = 'Laudo completo copiado! Agora basta colar (Ctrl+V) diretamente no AGHU.'
  } catch {
    mensagemErro.value = 'Não foi possível copiar automaticamente. Use o botão "Exportar Laudo Oficial (PDF)".'
  }
}

const imprimirJanela = () => {
  window.print()
}

onMounted(async () => {
  await carregarCatalogos()
  await carregarFilaRecebidos()
})
</script>
