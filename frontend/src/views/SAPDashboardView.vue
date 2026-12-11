<template>
  <div class="p-3 sm:p-6 space-y-4 sm:space-y-6">
    <!-- Cabeçalho do Painel SAP -->
    <header class="flex flex-col justify-between gap-3 lg:flex-row lg:items-center bg-white p-4 sm:p-5 rounded-xl shadow-sm border border-slate-200">
      <div>
        <h1 class="text-lg sm:text-2xl md:text-3xl font-extrabold text-blue-900 tracking-tight leading-snug">
          HC-UFPE / EBSERH - Serviço de Anatomia Patológica (SAP)
        </h1>
        <p class="text-xs sm:text-sm text-slate-600 mt-1">
          SISPATO — Monitoramento em Tempo Real de Amostras, Subprodutos, Laudos Prévios, SISCAN e Prazos Legais
        </p>
      </div>
    </header>

    <!-- Indicadores / KPIs Estratégicos (2 colunas no celular, 6 no desktop) -->
    <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 sm:gap-4">
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-blue-600">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Total no Sistema</span>
        <p class="text-xl sm:text-2xl font-bold text-slate-800 mt-0.5">{{ kpis.total_exames || 0 }}</p>
      </div>
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-amber-500">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Em Processamento</span>
        <p class="text-xl sm:text-2xl font-bold text-amber-600 mt-0.5">{{ kpis.em_andamento || 0 }}</p>
      </div>
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-red-600">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Congelação / Urg.</span>
        <p class="text-xl sm:text-2xl font-bold text-red-600 mt-0.5">{{ kpis.congelacoes_urgentes || 0 }}</p>
      </div>
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-rose-600">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Alerta Prazo (≥15d)</span>
        <p class="text-xl sm:text-2xl font-bold text-rose-600 mt-0.5">{{ kpis.alerta_meta_20_dias || 0 }}</p>
      </div>
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-purple-600">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Casos Oncológicos</span>
        <p class="text-xl sm:text-2xl font-bold text-purple-700 mt-0.5">{{ kpis.monitorados_lei_60_dias || 0 }}</p>
      </div>
      <div class="bg-white p-3 sm:p-4 rounded-xl shadow border-l-4 border-emerald-600">
        <span class="text-[10px] sm:text-xs font-semibold uppercase text-slate-400 block">Concluídos</span>
        <p class="text-xl sm:text-2xl font-bold text-emerald-600 mt-0.5">{{ kpis.concluidos || 0 }}</p>
      </div>
    </div>

    <!-- Alerta de Urgência / Congelação (CO) em Destaque (Reunião HC págs. 1 e 6) -->
    <div
      v-if="(kpis.congelacoes_urgentes || 0) > 0"
      class="mb-5 bg-rose-600 text-white rounded-xl shadow-lg p-3.5 sm:p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 border-2 border-rose-300"
    >
      <div class="flex items-center gap-3">
        <ExclamationTriangleIcon class="w-7 h-7 text-white shrink-0 animate-pulse" />
        <div>
          <p class="font-extrabold text-sm sm:text-base tracking-wide uppercase">
            ALERTA DE URGÊNCIA — {{ kpis.congelacoes_urgentes }} Exame(s) de Congelação (CO) / Prioridade Máxima na Fila!
          </p>
          <p class="text-xs text-rose-100">
            Paciente em centro cirúrgico aguardando resultado intraoperatório (~30 min). Priorize recebimento, corte e comunicação imediata ao patologista.
          </p>
        </div>
      </div>
      <button
        type="button"
        @click="filtroTipo = filtroTipo === 'CO' ? '' : 'CO'; carregarDados()"
        class="bg-white text-rose-700 hover:bg-rose-50 font-bold text-xs sm:text-sm px-4 py-2 rounded-lg shadow shrink-0"
      >
        {{ filtroTipo === 'CO' ? '↩️ Mostrar Todos os Exames' : 'Ver Apenas Congelações (CO)' }}
      </button>
    </div>

    <!-- Lista de Exames em Tempo Real -->
    <div class="bg-white rounded-xl shadow p-3.5 sm:p-6">
      <div class="flex flex-col md:flex-row md:items-center justify-between mb-4 gap-2">
        <h2 class="text-xl font-bold text-slate-800 flex items-center gap-2">
          <ClipboardDocumentListIcon class="w-5 h-5 text-blue-800 shrink-0" />
          Fila de Exames por Etapa do Processo
        </h2>
        <span class="text-xs text-slate-500">
          Códigos SAP: <strong>HP</strong> (Histopatológico) • <strong>IHQ</strong> (Imuno-histoquímica) • <strong>CO</strong> (Congelação - Topo) • <strong>CG / CCV</strong> (Citologia)
        </span>
      </div>

      <div v-if="erroCarga" class="mb-4 p-3 bg-rose-50 border border-rose-300 text-rose-800 rounded-lg text-sm flex items-center gap-2">
        <ExclamationTriangleIcon class="w-5 h-5 text-rose-600 shrink-0" />
        <span>{{ erroCarga }}</span>
      </div>

      <!-- Filtros Rápidos e Busca -->
      <form @submit.prevent="carregarDados()" class="mb-4 grid grid-cols-1 md:grid-cols-5 gap-2">
        <input
          v-model="busca"
          type="text"
          placeholder="Buscar por solicitação, código SAP, paciente, prontuário ou material..."
          class="md:col-span-2 border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <select v-model="filtroEtapa" @change="carregarDados()" class="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white">
          <option value="">Todas as Etapas</option>
          <option value="Recepção">Recepção / Triagem</option>
          <option value="Macroscopia">Macroscopia</option>
          <option value="Processamento">Processamento Técnico</option>
          <option value="Microscopia">Microscopia</option>
          <option value="Revisão">Revisão Patologista</option>
          <option value="A Coletar">A Coletar (AGHU)</option>
          <option value="Concluído">Concluído / Liberado</option>
        </select>
        <select v-model="filtroTipo" @change="carregarDados()" class="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white">
          <option value="">Todos os Tipos (HP/CO/IHQ/CG/CCV)</option>
          <option value="CO">CO — Congelação (Urgente)</option>
          <option value="HP">HP — Histopatológico</option>
          <option value="IHQ">IHQ — Imuno-histoquímica</option>
          <option value="CG">CG — Citopatologia Geral</option>
          <option value="CCV">CCV — Citologia Cérvico-Vaginal</option>
        </select>
        <div class="flex items-center gap-2">
          <label class="flex items-center gap-1.5 text-xs text-slate-700 cursor-pointer">
            <input type="checkbox" v-model="somenteAtivos" @change="carregarDados()" class="rounded text-blue-600" />
            Somente em aberto
          </label>
          <button type="submit" class="ml-auto bg-blue-700 hover:bg-blue-800 text-white text-sm font-medium px-4 py-2 rounded-lg">
            Filtrar
          </button>
        </div>
      </form>

      <!-- VISUALIZAÇÃO EM CARDS PARA CELULAR (md:hidden) -->
      <div class="md:hidden space-y-3">
        <div
          v-for="exame in exames"
          :key="`mob-${exame.codigo_sap}-${exame.codigo_solicitacao}`"
          :class="[
            'p-3.5 rounded-xl border text-xs space-y-2',
            exame.sigla_exame === 'CO' || exame.urgente ? 'bg-red-50/50 border-red-300' : 'bg-slate-50 border-slate-200',
            exame.recebido_no_sap ? 'border-l-4 border-l-emerald-500' : ''
          ]"
        >
          <div class="flex justify-between items-start gap-2">
            <div>
              <span class="font-mono font-extrabold text-blue-900 text-sm">{{ exame.codigo_sap }}</span>
              <span
                v-if="exame.sigla_exame === 'CO' || exame.urgente"
                class="ml-1.5 px-1.5 py-0.5 bg-red-600 text-white text-[10px] font-bold rounded"
              >
                URGENTE
              </span>
              <p class="font-bold text-slate-800 mt-0.5">{{ exame.nome_paciente }} (Pront: {{ exame.prontuario_paciente || 'SUS' }})</p>
            </div>
            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-900 shrink-0">
              {{ exame.etapa_atual }}
            </span>
          </div>

          <p class="text-slate-600">
            <strong>{{ exame.tipo_exame }} ({{ exame.sigla_exame }})</strong> • {{ exame.quantidade_amostras }} amostra(s) — {{ exame.descricao_material }}
          </p>

          <div class="flex flex-wrap justify-between items-center gap-2 text-[11px] text-slate-500 border-t border-slate-200 pt-2">
            <span class="inline-flex items-center gap-1" :class="exame.dias_decorridos >= 15 ? 'text-rose-600 font-bold' : 'font-semibold text-slate-700'">
              <ClockIcon class="w-3.5 h-3.5 shrink-0" />
              {{ exame.dias_decorridos }}º dia (Meta {{ exame.meta_dias_limite }}d)
            </span>
            <div class="flex gap-1.5">
              <button
                @click="abrirDetalhes(exame)"
                class="bg-blue-700 text-white font-semibold px-2.5 py-1 rounded text-[11px] inline-flex items-center gap-1"
              >
                <Squares2X2Icon class="w-3.5 h-3.5 shrink-0" />
                Árvore
              </button>
              <router-link
                v-if="!exame.recebido_no_sap"
                :to="`/recepcao?solicitacao=${exame.codigo_solicitacao}`"
                class="bg-emerald-600 text-white font-semibold px-2.5 py-1 rounded text-[11px]"
              >
                Receber →
              </router-link>
            </div>
          </div>
        </div>
      </div>

      <!-- TABELA COMPLETA PARA TABLET/DESKTOP (hidden md:block) -->
      <div class="hidden md:block overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-slate-100 text-slate-700 text-xs uppercase tracking-wider">
              <th class="p-3">Código SAP / Solicitação AGHU</th>
              <th class="p-3">Paciente / Prontuário</th>
              <th class="p-3">Tipo de Exame / Material</th>
              <th class="p-3">Origem / Último Operador</th>
              <th class="p-3">Etapa Atual & Pré-Laudo</th>
              <th class="p-3">Tempo Decorrido (SLA)</th>
              <th class="p-3">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-200 text-sm">
            <tr
              v-for="exame in exames"
              :key="`${exame.codigo_sap}-${exame.codigo_solicitacao}`"
              :class="[
                'hover:bg-slate-50 transition',
                exame.sigla_exame === 'CO' || exame.urgente ? 'bg-red-50/40' : '',
                exame.recebido_no_sap ? 'border-l-4 border-emerald-500' : ''
              ]"
            >
              <td class="p-3">
                <div class="flex items-center gap-1.5">
                  <span class="font-mono font-extrabold text-blue-900 text-base">
                    {{ exame.codigo_sap }}
                  </span>
                  <span
                    v-if="exame.sigla_exame === 'CO' || exame.urgente"
                    class="px-1.5 py-0.5 bg-red-600 text-white text-[10px] font-extrabold uppercase rounded animate-pulse inline-flex items-center gap-1"
                  >
                    <ExclamationTriangleIcon class="w-3 h-3 shrink-0" />
                    URGENTE
                  </span>
                </div>
                <span class="text-xs text-slate-500 font-medium block">
                  Solicitação: <strong>#{{ exame.codigo_solicitacao }}</strong> ({{ exame.origem_peca || 'HC' }})
                </span>
                <span v-if="exame.exame_origem_codigo" class="text-[11px] text-indigo-700 font-semibold inline-flex items-center gap-1">
                  <LinkIcon class="w-3 h-3 shrink-0" />
                  Vinculado a: {{ exame.exame_origem_codigo }}
                </span>
              </td>

              <td class="p-3">
                <span class="font-bold text-slate-800">{{ exame.nome_paciente }}</span>
                <span class="block text-xs text-slate-500">Prontuário: {{ exame.prontuario_paciente || 'SUS Externo' }}</span>
              </td>

              <td class="p-3 max-w-xs">
                <div class="flex flex-wrap items-center gap-1 mb-1">
                  <span class="px-2 py-0.5 bg-blue-100 text-blue-900 text-xs font-bold rounded">
                    {{ exame.tipo_exame }} ({{ exame.sigla_exame }})
                  </span>
                  <span v-if="exame.suspeita_neoplasia" class="px-2 py-0.5 bg-rose-100 text-rose-800 text-xs font-bold rounded">
                    Onco
                  </span>
                  <span v-if="exame.requer_siscan" class="px-2 py-0.5 bg-pink-100 text-pink-800 text-[10px] font-bold rounded">
                    SISCAN {{ exame.siscan_lancado ? '✓' : 'Pend.' }}
                  </span>
                  <span class="px-2 py-0.5 bg-slate-200 text-slate-700 text-xs font-semibold rounded">
                    {{ exame.quantidade_amostras }} frasco(s)
                  </span>
                </div>
                <span class="block text-xs text-slate-600 truncate" :title="exame.descricao_material">
                  <strong>Material:</strong> {{ exame.descricao_material }}
                </span>
                <span v-if="exame.recebido_no_sap" class="inline-flex items-center gap-1 text-[11px] text-emerald-700 font-semibold mt-0.5">
                  <BeakerIcon class="w-3.5 h-3.5 shrink-0" />
                  {{ exame.quantidade_cassetes || 0 }} cassete(s) • {{ exame.quantidade_blocos || 0 }} bloco(s) • {{ exame.quantidade_laminas || 0 }} lâmina(s)
                </span>
              </td>

              <td class="p-3 text-xs text-slate-600">
                <span class="font-semibold text-slate-700 block">{{ exame.origem }}</span>
                <span class="text-[11px] text-slate-500">Última ação: <strong>{{ exame.ultimo_operador || 'AGHU' }}</strong></span>
              </td>

              <td class="p-3">
                <span
                  class="px-2.5 py-1 text-xs font-semibold rounded-full inline-block"
                  :class="
                    exame.etapa_atual.includes('Concluído')
                      ? 'bg-emerald-100 text-emerald-800'
                      : exame.recebido_no_sap
                      ? 'bg-blue-100 text-blue-800'
                      : 'bg-amber-100 text-amber-800'
                  "
                >
                  {{ exame.etapa_atual }}
                </span>
                <span class="block text-[11px] text-slate-500 mt-1">
                  <strong>Pré-laudo:</strong> {{ exame.status_pre_laudo || exame.laudo_final_aghu }}
                </span>
              </td>

              <td class="p-3 text-xs">
                <div class="font-bold inline-flex items-center gap-1" :class="exame.dias_decorridos >= 15 ? 'text-rose-600' : 'text-slate-800'">
                  <ClockIcon class="w-3.5 h-3.5 shrink-0" />
                  {{ exame.dias_decorridos }}º dia corrido <span class="font-normal text-slate-500">(Meta: {{ exame.meta_dias_limite }}d)</span>
                </div>
                <div v-if="exame.suspeita_neoplasia" class="text-purple-700 font-semibold mt-0.5 inline-flex items-center gap-1">
                  <ShieldCheckIcon class="w-3.5 h-3.5 shrink-0" />
                  Onco: {{ exame.dias_decorridos }}º dia <span class="font-normal text-slate-500">(Lei: {{ exame.lei_onco_limite }}d)</span>
                </div>
                <div v-if="exame.alerta_retencao_etapa" class="text-amber-700 font-bold text-[11px] mt-0.5 inline-flex items-center gap-1">
                  <ExclamationTriangleIcon class="w-3.5 h-3.5 shrink-0" />
                  Retido além do prazo da etapa
                </div>
              </td>

              <td class="p-3">
                <div class="flex flex-col gap-1">
                  <button
                    @click="abrirDetalhes(exame)"
                    class="text-xs bg-blue-50 hover:bg-blue-100 text-blue-900 border border-blue-200 font-semibold px-3 py-1.5 rounded transition inline-flex items-center justify-center gap-1"
                  >
                    <Squares2X2Icon class="w-3.5 h-3.5 shrink-0" />
                    Árvore & Histórico
                  </button>
                  <router-link
                    v-if="!exame.recebido_no_sap"
                    :to="`/recepcao?solicitacao=${exame.codigo_solicitacao}`"
                    class="text-center text-xs bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 font-semibold px-3 py-1 rounded transition"
                  >
                    Iniciar Recebimento →
                  </router-link>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="mt-4 flex flex-col md:flex-row items-center justify-between gap-2 text-xs text-slate-500">
        <span>Exibindo {{ exames.length }} de {{ totalFiltrado }} exame(s)</span>
        <button
          v-if="exames.length < totalFiltrado"
          @click="carregarDados(true)"
          :disabled="carregando"
          class="bg-slate-200 hover:bg-slate-300 text-slate-800 font-medium px-4 py-2 rounded-lg transition disabled:opacity-50"
        >
          {{ carregando ? 'Carregando...' : 'Carregar mais' }}
        </button>
      </div>
    </div>

    <!-- MODAL: VISÃO UNIFICADA, ÁRVORE HIERÁRQUICA DE SUBPRODUTOS E AUDITORIA (RF040 a RF042) -->
    <div v-if="exameSelecionado" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-4xl w-full p-6 shadow-2xl max-h-[92vh] overflow-y-auto">
        <div class="flex justify-between items-start border-b border-slate-200 pb-4 mb-4">
          <div>
            <div class="flex items-center gap-2">
              <h3 class="text-xl font-extrabold text-blue-900">
                Exame {{ exameSelecionado.codigo_sap }} (Solicitação #{{ exameSelecionado.codigo_solicitacao }})
              </h3>
              <span v-if="exameSelecionado.urgente" class="px-2 py-0.5 bg-red-600 text-white text-xs font-bold rounded">
                URGENTE
              </span>
            </div>
            <p class="text-sm text-slate-600 mt-1">
              Paciente: <strong>{{ exameSelecionado.nome_paciente }}</strong> • Prontuário: <strong>{{ exameSelecionado.prontuario_paciente || 'SUS' }}</strong> • Etapa: <strong>{{ exameSelecionado.etapa_atual }}</strong>
            </p>
          </div>
          <button @click="exameSelecionado = null" class="text-slate-400 hover:text-slate-700 text-xl font-bold">✕</button>
        </div>

        <div class="space-y-5">
          <!-- Dados Clínicos e Status do Pré-Laudo -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs">
            <div class="space-y-1.5">
              <p><strong>Tipo de Exame:</strong> {{ exameSelecionado.tipo_exame }} ({{ exameSelecionado.sigla_exame }})</p>
              <p><strong>Tipo de Peça:</strong> {{ exameSelecionado.tipo_peca || 'Geral' }}</p>
              <p><strong>Material Analisado:</strong> {{ exameSelecionado.descricao_material }}</p>
              <p><strong>QR Code Mestre:</strong> <code class="bg-slate-200 px-1.5 py-0.5 rounded font-mono">{{ exameSelecionado.qr_code }}</code></p>
              <p v-if="exameSelecionado.exame_origem_codigo"><strong>Vínculo de Origem:</strong> {{ exameSelecionado.exame_origem_codigo }}</p>
            </div>
            <div class="space-y-1.5">
              <p><strong>Macroscopia:</strong> {{ exameSelecionado.laudo_macroscopico_formal }}</p>
              <p><strong>Status do Pré-Laudo (Consulta Recepção):</strong> <span class="font-bold text-blue-900">{{ exameSelecionado.status_pre_laudo || exameSelecionado.laudo_final_aghu }}</span></p>
              <p v-if="exameSelecionado.diagnostico_associado"><strong>Diagnóstico Associado:</strong> {{ exameSelecionado.diagnostico_associado }}</p>
              <p v-if="exameSelecionado.requer_siscan">
                <strong>Controle SISCAN (Ministério da Saúde):</strong>
                <span :class="exameSelecionado.siscan_lancado ? 'text-emerald-700 font-bold' : 'text-rose-700 font-bold'">
                  {{ exameSelecionado.siscan_lancado ? 'Lançado no SISCAN ✓' : 'Pendente de lançamento após liberação' }}
                </span>
              </p>
            </div>
          </div>

          <!-- Árvore Hierárquica de Subprodutos (Frasco -> Cassete -> Bloco -> Lâmina) -->
          <div v-if="exameSelecionado.arvore_subprodutos && exameSelecionado.arvore_subprodutos.length">
            <h4 class="font-bold text-slate-800 text-sm mb-2 flex items-center gap-1.5">
              <Squares2X2Icon class="w-4 h-4 text-blue-800 shrink-0" />
              Árvore Hierárquica de Subprodutos (Frasco → Cassete → Bloco → Lâmina)
            </h4>
            <div class="space-y-3">
              <div
                v-for="frasco in exameSelecionado.arvore_subprodutos"
                :key="frasco.qr_code"
                class="p-3.5 bg-slate-50 border border-slate-200 rounded-xl text-xs"
              >
                <div class="flex flex-wrap justify-between items-center gap-2 font-bold text-slate-900">
                  <span class="inline-flex items-center gap-1.5">
                    <BeakerIcon class="w-4 h-4 text-blue-700 shrink-0" />
                    Frasco #{{ frasco.numero_amostra }} — {{ frasco.descricao_material }} ({{ frasco.qr_code }})
                  </span>
                  <span class="px-2 py-0.5 bg-blue-100 text-blue-800 rounded text-[11px]">{{ frasco.status_frasco }}</span>
                </div>

                <!-- Cassetes do Frasco -->
                <div v-if="frasco.cassetes && frasco.cassetes.length" class="mt-2 pl-4 border-l-2 border-blue-300 space-y-2">
                  <div v-for="cas in frasco.cassetes" :key="cas.qr_code" class="bg-white p-2.5 rounded-lg border border-slate-200">
                    <div class="flex justify-between items-center font-semibold text-indigo-900">
                      <span class="inline-flex items-center gap-1.5">
                        <ArchiveBoxIcon class="w-3.5 h-3.5 text-indigo-700 shrink-0" />
                        Cassete {{ cas.sigla_cassete }}: {{ cas.codigo_cassete }}
                      </span>
                      <span class="text-[11px] text-slate-500">{{ cas.status_cassete }}</span>
                    </div>

                    <!-- Blocos do Cassete -->
                    <div v-if="cas.blocos && cas.blocos.length" class="mt-1.5 pl-4 border-l-2 border-indigo-300 space-y-1.5">
                      <div v-for="blk in cas.blocos" :key="blk.qr_code" class="bg-slate-50 p-2 rounded border border-slate-200">
                        <div class="flex justify-between items-center font-semibold text-amber-900">
                          <span class="inline-flex items-center gap-1.5">
                            <CubeIcon class="w-3.5 h-3.5 text-amber-700 shrink-0" />
                            Bloco: {{ blk.codigo_bloco }}
                          </span>
                          <span class="text-[11px]">
                            {{ blk.arquivado ? `Arquivado (${blk.local_arquivo})` : blk.realizou_corte ? 'Corte Realizado' : 'Aguardando Corte' }}
                          </span>
                        </div>

                        <!-- Lâminas do Bloco -->
                        <div v-if="blk.laminas && blk.laminas.length" class="mt-1 pl-4 border-l-2 border-emerald-400 space-y-1">
                          <div
                            v-for="lam in blk.laminas"
                            :key="lam.qr_code"
                            class="flex flex-wrap justify-between items-center bg-white px-2.5 py-1 rounded border border-slate-200 text-emerald-950"
                          >
                            <span class="inline-flex items-center gap-1.5">
                              <DocumentCheckIcon class="w-3.5 h-3.5 text-emerald-700 shrink-0" />
                              Lâmina: <strong>{{ lam.codigo_lamina }}</strong> ({{ lam.tipo_coloracao }} {{ lam.marcador_ihq || '' }})
                            </span>
                            <span class="text-[11px] font-semibold text-emerald-700">{{ lam.status_lamina }}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Histórico de Rejeições / Devoluções (Preservado mesmo após superado) -->
          <div v-if="exameSelecionado.rejeicoes_historico && exameSelecionado.rejeicoes_historico.length">
            <h4 class="font-bold text-rose-800 text-sm mb-2 flex items-center gap-1.5">
              <ExclamationTriangleIcon class="w-4 h-4 text-rose-700 shrink-0" />
              Histórico de Não Conformidades / Rejeições (Justificativa de SLA)
            </h4>
            <div class="space-y-2">
              <div
                v-for="rej in exameSelecionado.rejeicoes_historico"
                :key="rej.id"
                class="p-3 bg-rose-50 border-l-4 border-rose-600 rounded text-xs"
              >
                <div class="flex justify-between font-bold text-rose-900">
                  <span>{{ rej.tipo_inconformidade }} — {{ rej.motivo_padrao }}</span>
                  <span>{{ rej.data_rejeicao }} ({{ rej.superada ? 'Superada em ' + rej.data_superacao : 'Ativa / Aguardando Retorno' }})</span>
                </div>
                <p v-if="rej.detalhe_outros" class="text-rose-800 mt-1">Detalhe: {{ rej.detalhe_outros }}</p>
              </div>
            </div>
          </div>

          <!-- Trilha de Auditoria e Movimentações -->
          <div>
            <h4 class="font-bold text-slate-700 text-sm mb-2 flex items-center gap-1.5">
              <ClipboardDocumentListIcon class="w-4 h-4 text-slate-700 shrink-0" />
              Trilha de Auditoria e Histórico de Movimentação
            </h4>
            <div class="space-y-2">
              <div v-for="(log, idx) in exameSelecionado.historico" :key="idx" class="p-3 bg-blue-50 border-l-4 border-blue-600 rounded text-xs">
                <div class="flex justify-between font-semibold text-blue-900 mb-1">
                  <span>{{ log.etapa }} — Perfil: {{ log.perfil }}</span>
                  <span class="text-slate-500">{{ log.timestamp }}</span>
                </div>
                <p class="text-slate-700">{{ log.acao }}</p>
                <span class="text-slate-400 text-[10px] mt-1 block">Operador autenticado: {{ log.operador }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-6 flex justify-end gap-2">
          <button @click="exameSelecionado = null" class="bg-blue-700 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-blue-800">
            Fechar
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import api from '../services/api'
import {
  ArchiveBoxIcon,
  BeakerIcon,
  ClipboardDocumentListIcon,
  ClockIcon,
  CubeIcon,
  DocumentCheckIcon,
  ExclamationTriangleIcon,
  LinkIcon,
  ShieldCheckIcon,
  Squares2X2Icon
} from '@heroicons/vue/24/outline'

const kpis = ref<any>({})
const exames = ref<any[]>([])
const exameSelecionado = ref<any>(null)
const busca = ref('')
const filtroEtapa = ref('')
const filtroTipo = ref('')
const somenteAtivos = ref(true)
const totalFiltrado = ref(0)
const carregando = ref(false)
const erroCarga = ref('')
const LIMITE = 100

const carregarDados = async (acumular = false, tentativa = 1) => {
  carregando.value = true
  erroCarga.value = ''
  try {
    const res = await api.get('/api/sap/exames', {
      params: {
        limite: LIMITE,
        offset: acumular ? exames.value.length : 0,
        busca: busca.value || undefined,
        etapa: filtroEtapa.value || undefined,
        tipo_exame: filtroTipo.value || undefined,
        somente_ativos: somenteAtivos.value,
      }
    })
    kpis.value = res.data.kpis
    exames.value = acumular ? [...exames.value, ...res.data.exames] : res.data.exames
    totalFiltrado.value = res.data.total_filtrado
  } catch (err: any) {
    console.error('Erro ao carregar dados do SAP:', err)
    // O servidor gratuito do Render "dorme" sem uso e leva ~50s para acordar: tenta novamente sozinho
    if (!err.response?.data?.detail && tentativa < 4) {
      erroCarga.value = `Aguardando o servidor iniciar (tentativa ${tentativa} de 3)... isso pode levar até 1 minuto.`
      setTimeout(() => carregarDados(acumular, tentativa + 1), 15000)
      return
    }
    erroCarga.value =
      err.response?.data?.detail ||
      'Não foi possível conectar ao servidor da API. Aguarde alguns segundos e clique em "Atualizar Painel".'
  } finally {
    carregando.value = false
  }
}

const abrirDetalhes = async (exame: any) => {
  try {
    const codigo = exame.recebido_no_sap ? exame.codigo_sap : exame.codigo_solicitacao
    const res = await api.get(`/api/sap/rastreabilidade/${encodeURIComponent(codigo)}`)
    exameSelecionado.value = res.data.exame
  } catch {
    exameSelecionado.value = exame
  }
}

let intervaloPainel: ReturnType<typeof setInterval> | null = null

const atualizarSeVisivel = () => {
  if (document.visibilityState === 'visible' && !carregando.value) {
    carregarDados()
  }
}

onMounted(() => {
  carregarDados()
  window.addEventListener('focus', atualizarSeVisivel)
  document.addEventListener('visibilitychange', atualizarSeVisivel)
  intervaloPainel = setInterval(atualizarSeVisivel, 15000)
})

onUnmounted(() => {
  window.removeEventListener('focus', atualizarSeVisivel)
  document.removeEventListener('visibilitychange', atualizarSeVisivel)
  if (intervaloPainel) {
    clearInterval(intervaloPainel)
    intervaloPainel = null
  }
})
</script>
