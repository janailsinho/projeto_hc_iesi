<template>
  <div class="min-h-screen bg-slate-50 p-3 sm:p-6 space-y-4 sm:space-y-6">
    <!-- Cabeçalho da Tela de Recepção -->
    <header class="flex flex-col justify-between gap-3 lg:flex-row lg:items-center bg-white p-4 sm:p-5 rounded-xl shadow-sm border border-slate-200">
      <div>
        <h1 class="text-lg sm:text-2xl md:text-3xl font-extrabold text-blue-900 tracking-tight">
          Recepção e Triagem de Amostras (HC / AGHU & SUS)
        </h1>
        <p class="text-sm text-slate-600 mt-1">
          Leitura via bipador (7 ou 10 dígitos), conferência por amostra, controle de rejeições, etiquetas Zebra/Argox (Norma Zero) e Ficha de Trabalho
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <!-- Simulador de Perfil de Acesso (RBAC - RF002) -->
        <div class="bg-slate-100 px-3 py-2 rounded-lg border border-slate-300 flex items-center gap-2">
          <span class="text-xs font-bold uppercase text-slate-500">Perfil Ativo:</span>
          <select
            v-model="perfilAtivo"
            :disabled="authStore.isAuthenticated && !authStore.isAdmin"
            class="bg-transparent text-xs font-bold text-blue-900 focus:outline-none cursor-pointer disabled:cursor-not-allowed disabled:opacity-75"
          >
            <option value="Recepcionista">Recepcionista (Triagem)</option>
            <option value="Macroscopista">Macroscopista</option>
            <option value="Técnico de Laboratório">Técnico de Laboratório</option>
            <option value="Residente">Residente</option>
            <option value="Médico Patologista">Médico Patologista</option>
          </select>
        </div>
      </div>
    </header>

    <!-- Alerta RBAC (RF002) -->
    <div v-if="perfilAtivo !== 'Recepcionista' && perfilAtivo !== 'Médico Patologista'" class="p-4 bg-rose-50 border-l-4 border-rose-600 text-rose-900 rounded-lg text-sm shadow-sm flex items-center gap-2">
      <ExclamationTriangleIcon class="w-5 h-5 text-rose-700 shrink-0" />
      <span><strong>Controle de Acesso por Perfil (RBAC):</strong> O perfil <strong>{{ perfilAtivo }}</strong> possui acesso somente leitura na Triagem. Altere para <strong>Recepcionista</strong> para registrar recebimentos ou rejeições.</span>
    </div>

    <!-- Abas de Fluxo da Recepção -->
    <div class="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
      <button
        @click="abaAtiva = 'HC'"
        :class="abaAtiva === 'HC' ? 'bg-blue-800 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <BuildingOffice2Icon class="w-4 h-4 shrink-0" />
        Peça Interna HC-UFPE (Importação AGHU / Bipador)
      </button>
      <button
        @click="abaAtiva = 'SUS'"
        :class="abaAtiva === 'SUS' ? 'bg-emerald-700 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <TruckIcon class="w-4 h-4 shrink-0" />
        Peça Externa SUS / Prefeituras (Cadastro CNS/CPF)
      </button>
      <button
        @click="abaAtiva = 'REJEICOES'; carregarRejeicoes()"
        :class="abaAtiva === 'REJEICOES' ? 'bg-rose-700 text-white shadow' : 'bg-white text-slate-700 hover:bg-slate-100 border border-slate-300'"
        class="px-4 py-2.5 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">
        <ClipboardDocumentListIcon class="w-4 h-4 shrink-0" />
        Relação de Amostras Rejeitadas / Devolvidas ({{ listaRejeicoes.filter(r => !r.superada).length }})
      </button>
    </div>

    <!-- Alertas de Erro -->
    <div v-if="erroRecebimento" class="p-4 bg-rose-100 border-l-4 border-rose-600 text-rose-800 text-sm rounded-lg">
      {{ erroRecebimento }}
    </div>

    <!-- ======================================================================= -->
    <!-- ABA 1: PEÇA INTERNA HC (INTEGRAÇÃO AGHU + BIPADOR 7 OU 10 DÍGITOS)     -->
    <!-- ======================================================================= -->
    <div v-if="abaAtiva === 'HC'" class="space-y-6">
      <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
        <label class="block text-xs font-bold uppercase text-slate-700 mb-2">
          Bipar Código de Barras (7 dígitos da Solicitação ou 10 dígitos Solicitação+Amostra) ou Buscar Prontuário:
        </label>
        <div class="flex flex-col sm:flex-row gap-3">
          <input
            v-model="inputCodigoSolicitacao"
            @keyup.enter="consultarSolicitacaoCSV"
            type="text"
            class="flex-1 border border-slate-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600"
          />
          <button
            @click="consultarSolicitacaoCSV"
            class="bg-blue-700 hover:bg-blue-800 text-white font-semibold px-6 py-2.5 rounded-lg text-sm shadow transition inline-flex items-center justify-center gap-1.5">
            <MagnifyingGlassIcon class="w-4 h-4 shrink-0" />
            Consultar no AGHU
          </button>
        </div>
      </div>

      <!-- Resultado da Consulta AGHU -->
      <div v-if="solicitacaoEncontrada" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Coluna Esquerda: Dados do Paciente e da Solicitação AGHU -->
        <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-4">
          <div class="flex justify-between items-center border-b border-slate-100 pb-3">
            <h2 class="text-base font-bold text-slate-800">2. Dados Importados do AGHU</h2>
            <span class="font-mono font-bold text-blue-800 bg-blue-50 px-2.5 py-1 rounded text-xs">
              #{{ solicitacaoEncontrada.codigo_solicitacao }}
            </span>
          </div>

          <div class="space-y-3 text-xs">
            <div>
              <span class="text-slate-400 uppercase font-semibold block">Paciente / Prontuário (Norma Zero)</span>
              <p class="text-sm font-bold text-slate-800 mt-0.5">{{ solicitacaoEncontrada.nome_paciente }}</p>
              <p class="text-slate-600">Prontuário: <strong>{{ solicitacaoEncontrada.prontuario }}</strong> • Nasc: <strong>{{ solicitacaoEncontrada.data_nascimento }}</strong></p>
            </div>

            <div>
              <span class="text-slate-400 uppercase font-semibold block">Data / Origem / Especialidade</span>
              <p class="font-semibold text-slate-700 mt-0.5">
                {{ solicitacaoEncontrada.data_solicitacao }} — {{ solicitacaoEncontrada.origem }} ({{ solicitacaoEncontrada.unidade }} / {{ solicitacaoEncontrada.especialidade }})
              </p>
            </div>

            <div>
              <span class="text-slate-400 uppercase font-semibold block">Informações Clínicas (AGHU)</span>
              <p class="text-slate-700 bg-slate-50 p-3 rounded-lg border border-slate-200 mt-1 leading-relaxed">
                {{ solicitacaoEncontrada.informacoes_clinica || 'Sem informações clínicas adicionais registradas.' }}
              </p>
            </div>

            <div class="bg-blue-50 p-4 rounded-xl border border-blue-200 flex justify-between items-center">
              <div>
                <span class="text-[11px] uppercase font-bold text-blue-800 block">Total de Amostras na Requisição</span>
                <span class="text-xs text-slate-600">Tipo: <strong>{{ solicitacaoEncontrada.tipo_peca }}</strong></span>
                <span v-if="solicitacaoEncontrada.requer_siscan" class="inline-flex items-center gap-1 text-[11px] font-bold text-pink-700 mt-0.5">
                  <ShieldCheckIcon class="w-3.5 h-3.5 shrink-0" />
                  Caso Monitorado SISCAN (Mama / Colo Uterino)
                </span>
              </div>
              <span class="text-3xl font-extrabold text-blue-900">{{ solicitacaoEncontrada.total_amostras }}</span>
            </div>

            <!-- Histórico de Rejeições anteriores desta solicitação -->
            <div v-if="solicitacaoEncontrada.rejeicoes_historico && solicitacaoEncontrada.rejeicoes_historico.length" class="p-3 bg-rose-50 border border-rose-200 rounded-xl">
              <span class="font-bold text-rose-900 flex items-center gap-1 mb-1">
                <ExclamationTriangleIcon class="w-4 h-4 text-rose-700 shrink-0" />
                Histórico de Rejeições desta Solicitação:
              </span>
              <div v-for="r in solicitacaoEncontrada.rejeicoes_historico" :key="r.id" class="text-[11px] text-rose-800 border-t border-rose-200 pt-1 mt-1">
                <strong>{{ r.motivo_padrao }}</strong> ({{ r.data_rejeicao }}) —
                <span class="font-semibold">{{ r.superada ? 'Superada ✓' : 'Aguardando correção' }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Coluna Direita (2/3): Reconhecimento de Tipos de Exame, Checklist de Frascos e Recebimento/Rejeição -->
        <div class="lg:col-span-2 bg-white p-6 rounded-xl shadow-sm border border-slate-200 flex flex-col justify-between space-y-5">
          <div>
            <!-- Alerta de Solicitação Mista (Ex: HP + IHQ ou CO + HP na mesma solicitação — Reunião págs. 34-40) -->
            <div v-if="solicitacaoEncontrada.multiplos_tipos_exame" class="mb-4 p-4 bg-indigo-50 border-l-4 border-indigo-600 rounded-lg text-xs text-indigo-950">
              <p class="font-bold text-sm mb-2 flex items-center gap-1.5">
                <ArrowPathIcon class="w-4 h-4 text-indigo-700 shrink-0" />
                Solicitação com Múltiplos Tipos de Exame Detectados (Recepção Individualizada por Exame):
              </p>
              <p class="mb-2">
                Esta requisição possui exames distintos (ex: Histopatológico + Imuno-histoquímica). Você pode receber apenas um tipo agora (o outro ficará como <em>Aguardando Recebimento</em>, sem constar em atraso) ou receber cada código separadamente:
              </p>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="grp in solicitacaoEncontrada.grupos_exame"
                  :key="grp.prefixo_sap"
                  type="button"
                  @click="selecionarGrupoExame(grp)"
                  :class="prefixoFiltroSelecionado === grp.prefixo_sap ? 'bg-indigo-800 text-white' : 'bg-white text-indigo-900 border border-indigo-300'"
                  class="px-3 py-1.5 rounded-lg font-bold transition"
                >
                  {{ grp.prefixo_sap }} — {{ grp.tipo_exame }} ({{ grp.amostras.length }} amostra[s])
                  <span v-if="grp.ja_recebido" class="ml-1 text-emerald-300">✓ Recebido ({{ grp.codigo_sap }})</span>
                </button>
              </div>
            </div>

            <div class="flex flex-col sm:flex-row sm:items-center justify-between border-b border-slate-100 pb-3 mb-4 gap-2">
              <div>
                <h2 class="text-base font-bold text-slate-800">
                  3. Conferência Física de Frascos e Descrição por Amostra ({{ amostrasMarcadas.length }} de {{ solicitacaoEncontrada.total_amostras }} selecionadas)
                </h2>
                <p class="text-xs text-slate-500">
                  Verifique se a identificação e a topografia do frasco (Amostra 1, 2, 3...) conferem com a descrição abaixo
                </p>
              </div>
              <div class="flex flex-wrap items-center gap-2">
                <label class="inline-flex items-center gap-1.5 text-xs bg-blue-50 hover:bg-blue-100 text-blue-900 font-bold px-3 py-1.5 rounded-lg border border-blue-200 cursor-pointer select-none transition">
                  <input
                    type="checkbox"
                    :checked="todasAmostrasSelecionadas"
                    @change="alternarTodasAmostras"
                    class="h-4 w-4 text-blue-700 rounded cursor-pointer"
                  />
                  Selecionar tudo
                </label>
                <button
                  @click="abrirRejeicaoFaltaAmostra"
                  type="button"
                  class="text-xs bg-rose-50 hover:bg-rose-100 text-rose-800 font-bold px-3 py-1.5 rounded-lg border border-rose-300 transition inline-flex items-center gap-1.5">
                  <NoSymbolIcon class="w-4 h-4 shrink-0" />
                  Registrar Não Conformidade / Rejeitar
                </button>
              </div>
            </div>

            <!-- Lista de Amostras / Frascos do CSV com Descrição Individual Editável -->
            <div class="space-y-2.5 max-h-80 overflow-y-auto pr-1">
              <div
                v-for="item in solicitacaoEncontrada.amostras"
                :key="item.numero_amostra"
                class="flex items-start gap-3 p-3.5 rounded-xl border transition text-xs"
                :class="[
                  item.ja_recebida
                    ? 'bg-slate-100 border-slate-300 opacity-75'
                    : amostrasMarcadas.includes(item.numero_amostra)
                    ? 'bg-emerald-50/80 border-emerald-500 shadow-sm'
                    : 'bg-slate-50 border-slate-200 hover:bg-slate-100',
                  solicitacaoEncontrada.amostra_bipada_foco === item.numero_amostra ? 'ring-2 ring-blue-600' : ''
                ]"
              >
                <input
                  type="checkbox"
                  :value="item.numero_amostra"
                  v-model="amostrasMarcadas"
                  :disabled="item.ja_recebida"
                  class="mt-1 h-4 w-4 text-emerald-600 rounded cursor-pointer"
                />
                <div class="flex-1 space-y-1.5">
                  <div class="flex flex-wrap justify-between gap-2">
                    <span class="font-bold text-slate-900 text-sm">
                      Frasco / Amostra #{{ String(item.numero_amostra).padStart(3, '0') }} — {{ item.nome_exame }} ({{ item.prefixo_sap }})
                    </span>
                    <div class="flex items-center gap-1.5">
                      <span class="font-mono text-[10px] bg-white px-2 py-0.5 rounded border border-slate-300">
                        Bip: {{ item.codigo_bipagem }}
                      </span>
                      <span
                        class="px-2 py-0.5 rounded text-[10px] font-bold uppercase"
                        :class="item.ja_recebida ? 'bg-emerald-200 text-emerald-900' : 'bg-amber-100 text-amber-900'"
                      >
                        {{ item.ja_recebida ? `Recebida (${item.codigo_sap_recebido})` : `Status AGHU: ${item.status_item_exame}` }}
                      </span>
                    </div>
                  </div>
                  <div class="flex items-center gap-2">
                    <span class="font-bold text-slate-700 shrink-0">Descrição da Amostra #{{ item.numero_amostra }}:</span>
                    <input
                      v-model="descricoesEditadas[item.numero_amostra]"
                      :disabled="item.ja_recebida"
                      type="text"
                      class="flex-1 bg-white border border-slate-300 rounded px-2.5 py-1 text-xs font-semibold text-slate-800"
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Parâmetros de Triagem, Urgência e Botão Único de Confirmação -->
          <div class="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-4 text-xs">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label class="block font-bold text-slate-700 mb-1">Condição / Destino Após Triagem:</label>
                <select v-model="estagioEntrada" class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white">
                  <option value="Peça a Fresco / Formol (Para Macroscopia)">Peça em Formol / Fresco → Enviar para Macroscopia</option>
                  <option value="Bloco de Parafina Externo (Para Recorte/IHQ)">Bloco de Parafina → Enviar para Processamento Técnico</option>
                  <option value="Lâmina Pronta (Para Revisão/Microscopia)">Lâmina Externa Pronta → Enviar para Microscopia</option>
                </select>
              </div>
              <div>
                <label class="block font-bold text-slate-700 mb-1">Observações da Triagem (Opcional):</label>
                <input
                  v-model="observacaoRecepcao"
                  type="text"
                  placeholder="Opcional: observações da conferência física..."
                  class="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white"
                />
              </div>
            </div>

            <div class="pt-1">
              <div class="flex items-center gap-2">
                <input type="checkbox" id="checkOncoPage" v-model="flagNeoplasia" class="h-4 w-4 text-purple-600 rounded" />
                <label for="checkOncoPage" class="font-bold text-purple-900 cursor-pointer inline-flex items-center gap-1.5">
                  <ShieldCheckIcon class="w-4 h-4 text-purple-700 shrink-0" />
                  Suspeita Oncológica (Monitorar Lei dos 60 Dias)
                </label>
              </div>
            </div>

            <div
              v-if="amostrasPendentesEsperadas.length > 0 && !todasAmostrasSelecionadas && !solicitacaoEncontrada.ja_recebida"
              class="p-2.5 bg-amber-50 border border-amber-300 text-amber-900 rounded-lg font-semibold"
            >
              Regra do HC-UFPE: recebimento parcial não permitido. Confira todos os {{ amostrasPendentesEsperadas.length }} frasco(s) deste exame ou registre uma não conformidade.
            </div>

            <div class="flex justify-end pt-2 border-t border-slate-200">
              <button
                @click="confirmarRecebimentoHC"
                :disabled="(perfilAtivo !== 'Recepcionista' && perfilAtivo !== 'Médico Patologista') || solicitacaoEncontrada.ja_recebida || !todasAmostrasSelecionadas"
                class="w-full sm:w-auto px-6 py-3 rounded-xl text-white text-sm font-bold shadow-md transition disabled:opacity-50 disabled:cursor-not-allowed bg-emerald-600 hover:bg-emerald-700 inline-flex items-center justify-center gap-2">
                <CheckCircleIcon class="w-5 h-5 shrink-0" />
                Confirmar Recebimento ({{ amostrasMarcadas.length }} amostra[s]) e Gerar Código {{ prefixoFiltroSelecionado || solicitacaoEncontrada.prefixo_sugerido }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ======================================================================= -->
    <!-- ABA 2: PEÇA EXTERNA SUS / PREFEITURAS (RF005, RF006)                    -->
    <!-- ======================================================================= -->
    <div v-if="abaAtiva === 'SUS'" class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div
        v-if="codigoSolicitacaoReaberturaSUS"
        class="lg:col-span-2 p-3.5 bg-blue-50 border border-blue-300 rounded-xl flex flex-wrap items-center justify-between gap-2 text-xs text-blue-950"
      >
        <span>
          <strong>Correção de Devolução:</strong> reabrindo solicitação <span class="font-mono font-bold">#{{ codigoSolicitacaoReaberturaSUS }}</span>. Ao concluir o recebimento abaixo, ela sairá da relação de rejeitadas.
        </span>
        <button
          type="button"
          @click="codigoSolicitacaoReaberturaSUS = ''"
          class="px-2.5 py-1 bg-white border border-blue-300 rounded-lg font-semibold text-blue-900 hover:bg-blue-100"
        >
          Desvincular
        </button>
      </div>
      <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-4 text-xs">
        <h2 class="text-base font-bold text-slate-800 border-b pb-2">
          1. Identificação / Cadastro do Paciente SUS (CNS ou CPF)
        </h2>
        <p class="text-slate-500">
          O sistema verifica automaticamente se já existe registro pelo CPF ou CNS antes de criar um novo.
        </p>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="font-bold text-slate-700 block mb-1">CPF (11 dígitos):</label>
            <input v-model="formSUS.cpf" type="text" placeholder="Ex: 12345678901" class="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label class="font-bold text-slate-700 block mb-1">Cartão SUS / CNS (15 dígitos):</label>
            <input v-model="formSUS.cns" type="text" placeholder="Ex: 700001234567890" class="w-full border rounded-lg px-3 py-2" />
          </div>
          <div class="sm:col-span-2">
            <label class="font-bold text-slate-700 block mb-1">Nome Completo do Paciente:</label>
            <input v-model="formSUS.nome" type="text" placeholder="Nome completo sem abreviações" class="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label class="font-bold text-slate-700 block mb-1">Data de Nascimento:</label>
            <input
              v-model="formSUS.data_nascimento"
              type="date"
              class="w-full border rounded-lg px-3 py-2 bg-white"
            />
          </div>
          <div>
            <label class="font-bold text-slate-700 block mb-1">Município / Unidade Solicitante SUS:</label>
            <input v-model="formSUS.municipio_origem" type="text" placeholder="Ex: Prefeitura de Caruaru / UBS Centro" class="w-full border rounded-lg px-3 py-2" />
          </div>
        </div>
      </div>

      <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-4 text-xs">
        <h2 class="text-base font-bold text-slate-800 border-b pb-2">
          2. Dados da Peça Externa SUS e Geração de Protocolo SAP
        </h2>
        <div class="space-y-3">
          <div class="flex items-center justify-between">
            <label class="font-bold text-slate-700">
              Frascos / Amostras Recebidas ({{ formSUS.frascos.length }}):
            </label>
            <button
              type="button"
              @click="adicionarFrascoSUS"
              class="px-3 py-1 bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-300 rounded-lg font-bold text-[11px] transition"
            >
              + Adicionar Frasco
            </button>
          </div>

          <div class="space-y-3">
            <div
              v-for="(frasco, idx) in formSUS.frascos"
              :key="`frasco-sus-${idx}`"
              class="p-3.5 bg-slate-50 border border-slate-200 rounded-xl space-y-2.5"
            >
              <div class="flex items-center justify-between">
                <span class="px-2.5 py-0.5 bg-slate-200 text-slate-800 rounded font-mono font-bold text-[11px]">
                  Frasco / Amostra #{{ idx + 1 }}
                </span>
                <button
                  v-if="formSUS.frascos.length > 1"
                  type="button"
                  @click="removerFrascoSUS(idx)"
                  class="px-2.5 py-1 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-lg font-bold text-[11px]"
                  title="Remover frasco"
                >
                  Remover
                </button>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-bold text-slate-700 block mb-1">Tipo de Exame SAP:</label>
                  <select v-model="frasco.prefixo_exame" class="w-full border rounded-lg px-3 py-2 bg-white">
                    <option value="HP">HP — Histopatológico</option>
                    <option value="CCV">CCV — Citologia Cérvico-Vaginal (Preventivo)</option>
                    <option value="CG">CG — Citopatologia Geral</option>
                    <option value="IHQ">IHQ — Imuno-histoquímica (Bloco Externo)</option>
                  </select>
                </div>
                <div>
                  <label class="font-bold text-slate-700 block mb-1">Estágio Físico na Entrada:</label>
                  <select v-model="frasco.estagio_entrada" class="w-full border rounded-lg px-3 py-2 bg-white">
                    <option value="Peça a Fresco / Formol (Para Macroscopia)">Frasco em Formol (Para Macroscopia)</option>
                    <option value="Bloco de Parafina Externo (Para Recorte/IHQ)">Bloco de Parafina Externo (Para Recorte/IHQ)</option>
                    <option value="Lâmina Pronta (Para Revisão/Microscopia)">Lâmina Externa (Para Revisão)</option>
                  </select>
                </div>
              </div>

              <div>
                <label class="font-bold text-slate-700 block mb-1">Descrição do Material:</label>
                <input
                  v-model="frasco.descricao_material"
                  type="text"
                  :placeholder="`Descrição do material do Frasco #${idx + 1}...`"
                  class="w-full border rounded-lg px-3 py-2 bg-white"
                />
              </div>
            </div>
          </div>

          <div>
            <label class="font-bold text-slate-700 block mb-1">Informações Clínicas / Hipótese Diagnóstica:</label>
            <textarea v-model="formSUS.informacoes_clinicas" rows="2" placeholder="Resumo clínico da guia SIA/SUS..." class="w-full border rounded-lg px-3 py-2"></textarea>
          </div>
        </div>

        <button
          @click="confirmarRecebimentoSUS"
          class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-3 rounded-xl text-sm shadow transition inline-flex items-center justify-center gap-2">
          <CheckCircleIcon class="w-5 h-5 shrink-0" />
          Cadastrar Paciente SUS, Receber Amostra e Imprimir Etiqueta
        </button>
      </div>
    </div>

    <!-- CARD DE SUCESSO: ETIQUETAS INDIVIDUAIS (NORMA ZERO) + FICHA DE TRABALHO ÚNICA -->
    <div
      v-if="exameRecemGerado && (abaAtiva === 'HC' || abaAtiva === 'SUS')"
      ref="cardCodigoGerado"
      class="p-5 bg-emerald-50 border-2 border-emerald-500 text-emerald-950 rounded-xl shadow-sm space-y-4"
    >
      <div v-if="abaAtiva === 'SUS' && examesSUSGerados.length > 1" class="flex flex-wrap items-center gap-2 pb-3 border-b border-emerald-200 text-xs">
        <span class="font-bold text-emerald-900">Protocolos gerados ({{ examesSUSGerados.length }}):</span>
        <button
          v-for="ex in examesSUSGerados"
          :key="ex.codigo_sap"
          type="button"
          @click="exameRecemGerado = ex"
          :class="[
            'px-3 py-1 rounded-lg font-mono font-bold border transition',
            exameRecemGerado?.codigo_sap === ex.codigo_sap
              ? 'bg-emerald-700 text-white border-emerald-800'
              : 'bg-white text-emerald-900 border-emerald-300 hover:bg-emerald-100'
          ]"
        >
          {{ ex.codigo_sap }} ({{ ex.etapa_atual }})
        </button>
      </div>
      <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <span
            class="text-xs font-extrabold uppercase px-2 py-0.5 rounded"
            :class="exameRecemGerado.etapa_atual === 'Recepção / Triagem' ? 'bg-amber-200 text-amber-950' : 'bg-emerald-200 text-emerald-900'"
          >
            {{
              exameRecemGerado.etapa_atual === 'Recepção / Triagem'
                ? 'Código Gerado — Aguardando Confirmação para Macroscopia'
                : `Recebimento Concluído & Encaminhado para ${exameRecemGerado.etapa_atual}`
            }}
          </span>
          <h3 class="text-xl font-extrabold mt-1">
            Código SAP Gerado: <span class="font-mono text-blue-900">{{ exameRecemGerado.codigo_sap }}</span>
            <span v-if="exameRecemGerado.urgente" class="ml-2 px-2 py-0.5 bg-red-600 text-white text-xs rounded">URGENTE</span>
          </h3>
          <p class="text-xs text-slate-700 mt-0.5">
            QR Code: <code class="bg-white px-2 py-0.5 rounded border font-mono">{{ exameRecemGerado.qr_code }}</code> • Solicitação #{{ exameRecemGerado.codigo_solicitacao }}
            <span v-if="exameRecemGerado.exame_origem_codigo"> • Vínculo: <strong>{{ exameRecemGerado.exame_origem_codigo }}</strong></span>
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            @click="modalFichaAberta = true"
            class="bg-blue-700 hover:bg-blue-800 text-white font-bold px-4 py-2 rounded-lg text-xs shadow transition inline-flex items-center gap-1.5">
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Imprimir Ficha de Trabalho (Única da Recepção)
          </button>
          <button
            @click="abrirModalReversao(exameRecemGerado)"
            class="bg-rose-700 hover:bg-rose-800 text-white font-bold px-4 py-2 rounded-lg text-xs shadow transition inline-flex items-center gap-1.5"
            title="Cancela o recebimento antes da Macroscopia, volta a solicitação para Coletado e emite o Termo de Devolução">
            <ArrowUturnLeftIcon class="w-4 h-4 shrink-0" />
            Cancelar Recebimento / Devolver ao Setor
          </button>
          <button
            v-if="exameRecemGerado.etapa_atual === 'Recepção / Triagem'"
            @click="confirmarEnvioParaMacro(exameRecemGerado)"
            class="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-4 py-2 rounded-lg text-xs shadow transition inline-flex items-center gap-1.5">
            <CheckCircleIcon class="w-4 h-4 shrink-0" />
            Confirmar e Enviar para Macroscopia
          </button>
          <router-link
            v-else
            to="/bancadas"
            class="bg-indigo-700 hover:bg-indigo-800 text-white font-bold px-4 py-2 rounded-lg text-xs shadow transition">
            Ir para Macroscopia →
          </router-link>
        </div>
      </div>

      <!-- Impressão Individual de Etiqueta por Frasco -->
      <div class="bg-white p-4 rounded-xl border border-emerald-200">
        <h4 class="text-xs font-bold uppercase text-slate-700 mb-2 flex items-center gap-1.5">
          <TagIcon class="w-4 h-4 text-slate-600 shrink-0" />
          Etiquetas Térmicas Zebra/Argox por Frasco (Norma Zero: Nome do Paciente + Prontuário/Nasc) — Reimprima individualmente se rasgar/molhar:
        </h4>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          <div
            v-for="etq in exameRecemGerado.etiquetas_frascos"
            :key="etq.qr_code"
            class="p-3 bg-slate-50 rounded-lg border border-slate-300 text-xs flex flex-col justify-between gap-2"
          >
            <div>
              <div class="flex justify-between font-mono font-extrabold text-blue-900">
                <span>{{ exameRecemGerado.codigo_sap }} (Frasco #{{ etq.numero_amostra }})</span>
                <span>AGHU #{{ exameRecemGerado.codigo_solicitacao }}</span>
              </div>
              <p class="font-bold text-slate-900 mt-1">Pac: {{ etq.nome_paciente }}</p>
              <p class="text-[11px] text-slate-600">{{ etq.segundo_identificador }}</p>
              <p class="text-[11px] text-emerald-800 font-semibold mt-1">Mat: {{ etq.descricao_material }}</p>
              <p class="font-mono text-[10px] text-slate-500 mt-1">QR: {{ etq.qr_code }} | Bip: {{ etq.codigo_bipagem }}</p>
            </div>
            <button
              @click="etiquetaSelecionadaZPL = etq"
              class="w-full bg-slate-800 hover:bg-slate-900 text-white font-semibold py-1.5 rounded text-xs transition inline-flex items-center justify-center gap-1.5">
              <PrinterIcon class="w-3.5 h-3.5 shrink-0" />
              Imprimir Somente Etiqueta #{{ etq.numero_amostra }} (ZPL)
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ======================================================================= -->
    <!-- ABA 3: RELAÇÃO DE AMOSTRAS REJEITADAS / DEVOLVIDAS                      -->
    <!-- ======================================================================= -->
    <div v-if="abaAtiva === 'REJEICOES'" class="bg-white p-6 rounded-xl shadow-sm border border-slate-200 space-y-4">
      <div class="flex justify-between items-center">
        <div>
          <h2 class="text-lg font-bold text-slate-800">Relação de Amostras Rejeitadas e Devoluções ao Setor</h2>
          <p class="text-xs text-slate-500">
            Quando uma amostra rejeitada retorna corrigida e é recebida, ela sai das pendências ativas (status Superada), mas permanece registrada no histórico do caso.
          </p>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-xs">
          <thead>
            <tr class="bg-slate-100 text-slate-700 uppercase">
              <th class="p-3">Data / Hora</th>
              <th class="p-3">Solicitação / Amostra</th>
              <th class="p-3">Paciente / Prontuário</th>
              <th class="p-3">Tipo / Motivo da Não Conformidade</th>
              <th class="p-3">Responsável</th>
              <th class="p-3">Status</th>
              <th class="p-3">Ações / Termo</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-200">
            <tr v-for="rej in listaRejeicoes" :key="rej.id">
              <td class="p-3 font-mono">{{ rej.data_rejeicao }}</td>
              <td class="p-3 font-bold text-blue-900">#{{ rej.codigo_solicitacao }} (Amostra: {{ rej.numero_amostra }})</td>
              <td class="p-3">{{ rej.nome_paciente }} (Pront: {{ rej.prontuario }})</td>
              <td class="p-3">
                <span class="font-semibold text-rose-800">{{ rej.tipo_inconformidade }}: {{ rej.motivo_padrao }}</span>
                <span v-if="rej.detalhe_outros" class="block text-slate-600">Obs: {{ rej.detalhe_outros }}</span>
              </td>
              <td class="p-3">{{ rej.responsavel }}</td>
              <td class="p-3">
                <span class="px-2 py-0.5 rounded font-bold bg-rose-100 text-rose-800">
                  Devolvida / Aguardando Retorno
                </span>
              </td>
              <td class="p-3">
                <div class="flex flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    @click="abrirAmostraRejeitada(rej)"
                    class="bg-blue-700 hover:bg-blue-800 text-white font-semibold px-2.5 py-1 rounded text-[11px] inline-flex items-center gap-1"
                  >
                    Abrir p/ Corrigir
                  </button>
                  <button
                    type="button"
                    @click="termoDevolucaoImpresso = rej"
                    class="bg-slate-800 hover:bg-slate-900 text-white font-semibold px-2.5 py-1 rounded text-[11px] inline-flex items-center gap-1"
                  >
                    <PrinterIcon class="w-3.5 h-3.5 shrink-0" />
                    Termo Física
                  </button>
                </div>
              </td>
            </tr>
            <tr v-if="!listaRejeicoes.length">
              <td colspan="7" class="p-6 text-center text-slate-400">Nenhuma rejeição pendente no momento.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- MODAL: REGISTRAR NÃO CONFORMIDADE / REJEIÇÃO (LISTA FECHADA + OUTROS) -->
    <div v-if="modalRejeicaoAberto && solicitacaoEncontrada" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b pb-3">
          <h3 class="text-base font-extrabold text-rose-800 flex items-center gap-1.5">
            <NoSymbolIcon class="w-5 h-5 text-rose-700 shrink-0" />
            Registrar Não Conformidade / Rejeição (#{{ solicitacaoEncontrada.codigo_solicitacao }})
          </h3>
          <button @click="modalRejeicaoAberto = false" class="text-slate-400 hover:text-slate-700 text-lg font-bold">✕</button>
        </div>

        <div class="space-y-3">
          <div>
            <label class="font-bold text-slate-700 block mb-1">Tipo de Erro (Solicitação vs Frasco Físico):</label>
            <select v-model="formRejeicao.tipo_inconformidade" class="w-full border rounded-lg px-3 py-2 bg-white">
              <option value="Frasco / Material Físico">Erro no Frasco / Material Físico (Pode retornar com a mesma solicitação)</option>
              <option value="Solicitação AGHU">Erro na Solicitação AGHU (Exige nova solicitação)</option>
            </select>
          </div>

          <div>
            <label class="font-bold text-slate-700 block mb-1">Motivo Padronizado (Para Relatórios Gerenciais):</label>
            <select v-model="formRejeicao.motivo_padrao" class="w-full border rounded-lg px-3 py-2 bg-white">
              <option v-for="m in motivosRejeicao" :key="m" :value="m">{{ m }}</option>
            </select>
          </div>

          <!-- Campo de texto livre exibido APENAS quando seleciona "Outros" (Reunião pág. 9) -->
          <div v-if="formRejeicao.motivo_padrao === 'Outros'">
            <label class="font-bold text-rose-800 block mb-1">Descreva o Motivo Específico (Obrigatório para 'Outros'):</label>
            <textarea
              v-model="formRejeicao.detalhe_outros"
              rows="2"
              placeholder="Descreva detalhadamente a não conformidade..."
              class="w-full border border-rose-300 rounded-lg px-3 py-2"
            ></textarea>
          </div>

          <div>
            <label class="font-bold text-slate-700 block mb-1">Setor de Devolução / Contínuo:</label>
            <input v-model="formRejeicao.setor_devolucao" type="text" class="w-full border rounded-lg px-3 py-2" />
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-3 border-t">
          <button @click="modalRejeicaoAberto = false" class="px-4 py-2 rounded-lg bg-slate-200 text-slate-700 font-semibold">
            Cancelar
          </button>
          <button @click="salvarRejeicao" class="px-5 py-2 rounded-lg bg-rose-700 hover:bg-rose-800 text-white font-bold">
            Confirmar Rejeição e Devolução
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL: CANCELAR RECEBIMENTO / DEVOLVER AO SETOR (MOTIVO MANUAL OBRIGATÓRIO) -->
    <div v-if="modalReversaoAberto && exameParaReverter" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b pb-3">
          <h3 class="text-base font-extrabold text-rose-900 flex items-center gap-1.5">
            <ArrowUturnLeftIcon class="w-5 h-5 text-rose-700 shrink-0" />
            Cancelar Recebimento / Devolver ao Setor ({{ exameParaReverter.codigo_sap }})
          </h3>
          <button @click="modalReversaoAberto = false" class="text-lg font-bold text-slate-400">✕</button>
        </div>

        <p class="text-slate-600">
          Informe manualmente o motivo da devolução para gerar o Termo de Não Conformidade e Devolução.
        </p>

        <div v-if="erroReversao" class="p-2.5 bg-rose-50 border border-rose-300 text-rose-800 rounded-lg font-semibold">
          {{ erroReversao }}
        </div>

        <div class="space-y-3">
          <div>
            <label class="font-bold text-slate-700 block mb-1.5">Motivo da Devolução (Obrigatório):</label>
            <div class="max-h-48 overflow-y-auto border border-slate-200 rounded-lg divide-y divide-slate-100 bg-slate-50">
              <button
                v-for="m in motivosRejeicao"
                :key="`rev-${m}`"
                type="button"
                @click="formReversao.motivo_padrao = m"
                :class="[
                  'w-full text-left px-3 py-2 flex items-center gap-2 transition',
                  formReversao.motivo_padrao === m
                    ? 'bg-rose-50 text-rose-900 font-bold'
                    : 'bg-white text-slate-700 hover:bg-slate-50'
                ]"
              >
                <span
                  :class="[
                    'w-3.5 h-3.5 rounded-full border flex items-center justify-center shrink-0',
                    formReversao.motivo_padrao === m ? 'border-rose-700 bg-rose-700' : 'border-slate-400 bg-white'
                  ]"
                >
                  <span v-if="formReversao.motivo_padrao === m" class="w-1.5 h-1.5 rounded-full bg-white"></span>
                </span>
                <span>{{ m }}</span>
              </button>
            </div>
          </div>

          <div>
            <label class="font-bold text-slate-700 block mb-1">
              {{ formReversao.motivo_padrao === 'Outros' ? 'Descreva o Motivo Específico (Obrigatório):' : 'Observações Adicionais (Opcional):' }}
            </label>
            <textarea
              v-model="formReversao.detalhe_outros"
              rows="2"
              placeholder="Descreva o motivo da devolução do frasco / amostra..."
              class="w-full border border-slate-300 rounded-lg px-3 py-2"
            ></textarea>
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-3 border-t">
          <button @click="modalReversaoAberto = false" class="px-4 py-2 rounded-lg bg-slate-200 text-slate-700 font-semibold">
            Voltar
          </button>
          <button @click="reverterRecebimentoAtual(exameParaReverter)" class="px-5 py-2 rounded-lg bg-rose-700 hover:bg-rose-800 text-white font-bold">
            Confirmar Devolução e Emitir Termo
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL: VISUALIZAÇÃO DE ETIQUETA ZPL INDIVIDUAL -->
    <div v-if="etiquetaSelecionadaZPL" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b pb-2">
          <h3 class="text-base font-bold text-slate-800 flex items-center gap-1.5">
            <PrinterIcon class="w-5 h-5 text-slate-700 shrink-0" />
            Etiqueta Térmica Zebra/Argox (Frasco #{{ etiquetaSelecionadaZPL.numero_amostra }})
          </h3>
          <button @click="etiquetaSelecionadaZPL = null" class="text-lg font-bold text-slate-400">✕</button>
        </div>
        <div class="p-4 bg-slate-100 rounded-xl border-2 border-dashed border-slate-400 space-y-1">
          <p class="text-sm font-extrabold font-mono text-blue-900">{{ exameRecemGerado?.codigo_sap }} — Frasco #{{ etiquetaSelecionadaZPL.numero_amostra }}</p>
          <p class="font-bold text-slate-900">Paciente: {{ etiquetaSelecionadaZPL.nome_paciente }}</p>
          <p class="text-slate-700">{{ etiquetaSelecionadaZPL.segundo_identificador }}</p>
          <p class="font-semibold text-emerald-900">Material: {{ etiquetaSelecionadaZPL.descricao_material }}</p>
          <p class="font-mono text-[11px] text-slate-600">QR Code: {{ etiquetaSelecionadaZPL.qr_code }} | AGHU #{{ exameRecemGerado?.codigo_solicitacao }}</p>
        </div>
        <div>
          <span class="font-bold text-slate-600 block mb-1">Comando Nativo ZPL II enviado para a Impressora da Triagem:</span>
          <pre class="bg-slate-900 text-emerald-400 p-3 rounded-lg font-mono text-[11px] overflow-x-auto">{{ etiquetaSelecionadaZPL.zpl }}</pre>
        </div>
        <div class="flex justify-end gap-2">
          <button @click="imprimirJanela" class="bg-blue-700 text-white px-4 py-2 rounded-lg font-bold inline-flex items-center gap-1.5">
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Enviar para Impressora
          </button>
          <button @click="etiquetaSelecionadaZPL = null" class="bg-slate-200 text-slate-800 px-4 py-2 rounded-lg font-semibold">Fechar</button>
        </div>
      </div>
    </div>

    <!-- MODAL: FICHA DE TRABALHO ÚNICA DA RECEPÇÃO (Reunião págs. 20-22) -->
    <div v-if="modalFichaAberta && exameRecemGerado?.ficha_trabalho" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-2xl space-y-4 text-xs max-h-[90vh] overflow-y-auto">
        <div class="flex justify-between items-center border-b pb-3">
          <div>
            <h3 class="text-base font-extrabold text-blue-900">{{ exameRecemGerado.ficha_trabalho.titulo }}</h3>
            <p class="text-[11px] text-slate-500">Impressa exclusivamente na Recepção — acompanha os frascos com a descrição individual de cada amostra</p>
          </div>
          <button @click="modalFichaAberta = false" class="text-lg font-bold text-slate-400">✕</button>
        </div>

        <div class="grid grid-cols-2 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-300">
          <p><strong>Código SAP:</strong> <span class="font-mono text-sm font-extrabold text-blue-900">{{ exameRecemGerado.ficha_trabalho.codigo_sap }}</span></p>
          <p><strong>Solicitação AGHU:</strong> #{{ exameRecemGerado.ficha_trabalho.codigo_solicitacao }}</p>
          <p><strong>Paciente:</strong> {{ exameRecemGerado.ficha_trabalho.nome_paciente }}</p>
          <p><strong>Prontuário / Nasc:</strong> {{ exameRecemGerado.ficha_trabalho.prontuario }} ({{ exameRecemGerado.ficha_trabalho.data_nascimento }})</p>
          <p><strong>Origem / Especialidade:</strong> {{ exameRecemGerado.ficha_trabalho.origem_unidade }} ({{ exameRecemGerado.ficha_trabalho.especialidade }})</p>
          <p><strong>Recebido em:</strong> {{ exameRecemGerado.ficha_trabalho.data_recebimento }} por {{ exameRecemGerado.ficha_trabalho.responsavel_recepcao }}</p>
        </div>

        <div>
          <strong class="block text-slate-700 mb-1">Informações Clínicas:</strong>
          <p class="p-3 bg-slate-50 rounded border border-slate-200">{{ exameRecemGerado.ficha_trabalho.informacoes_clinicas }}</p>
        </div>

        <div>
          <strong class="block text-slate-700 mb-2">Relação Numerada de Amostras e Descrição do Material (Para Conferência na Macroscopia):</strong>
          <table class="w-full border-collapse border border-slate-300 text-xs">
            <thead>
              <tr class="bg-slate-100">
                <th class="border border-slate-300 p-2">Amostra #</th>
                <th class="border border-slate-300 p-2">QR Code do Frasco</th>
                <th class="border border-slate-300 p-2">Descrição do Material Anatômico</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="am in exameRecemGerado.ficha_trabalho.amostras" :key="am.qr_code">
                <td class="border border-slate-300 p-2 font-bold">Amostra {{ String(am.numero_amostra).padStart(3, '0') }}</td>
                <td class="border border-slate-300 p-2 font-mono">{{ am.qr_code }}</td>
                <td class="border border-slate-300 p-2 font-semibold">{{ am.descricao_material }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="flex justify-end gap-2 pt-2">
          <button @click="imprimirJanela" class="bg-blue-700 text-white px-4 py-2 rounded-lg font-bold inline-flex items-center gap-1.5">
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Imprimir Ficha
          </button>
          <button @click="modalFichaAberta = false" class="bg-slate-200 text-slate-800 px-4 py-2 rounded-lg font-semibold">Fechar</button>
        </div>
      </div>
    </div>

    <!-- MODAL: TERMO IMPRESSO DE NÃO CONFORMIDADE / DEVOLUÇÃO AO CONTÍNUO (Reunião 2 págs. 15 e 18) -->
    <div v-if="termoDevolucaoImpresso" class="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
        <div class="flex justify-between items-center border-b border-rose-200 pb-3">
          <div>
            <h3 class="text-base font-extrabold text-rose-900">
              <span class="flex items-center gap-1.5 font-bold">
                <DocumentCheckIcon class="w-4 h-4 text-rose-700 shrink-0" />
                TERMO DE NÃO CONFORMIDADE E DEVOLUÇÃO DE AMOSTRA (SAP / HC-UFPE)
              </span>
            </h3>
            <p class="text-[11px] text-slate-500">Via impressa para acompanhar o material devolvido pelo contínuo ao setor solicitante</p>
          </div>
          <button @click="termoDevolucaoImpresso = null" class="text-lg font-bold text-slate-400">✕</button>
        </div>

        <div class="p-4 bg-rose-50/70 rounded-xl border border-rose-300 space-y-2">
          <p><strong>Solicitação AGHU:</strong> <span class="font-mono font-bold text-sm">#{{ termoDevolucaoImpresso.codigo_solicitacao }}</span> (Amostra: {{ termoDevolucaoImpresso.numero_amostra }})</p>
          <p><strong>Paciente / Prontuário:</strong> {{ termoDevolucaoImpresso.nome_paciente }} (Pront: {{ termoDevolucaoImpresso.prontuario }})</p>
          <p><strong>Setor de Origem / Devolução:</strong> {{ termoDevolucaoImpresso.origem_unidade }} → {{ termoDevolucaoImpresso.setor_devolucao }}</p>
          <p><strong>Tipo de Ocorrência:</strong> {{ termoDevolucaoImpresso.tipo_inconformidade }}</p>
          <p><strong>Motivo da Recusa / Devolução:</strong> <span class="font-bold text-rose-900">{{ termoDevolucaoImpresso.motivo_padrao }}</span></p>
          <p v-if="termoDevolucaoImpresso.detalhe_outros"><strong>Observação Adicional:</strong> {{ termoDevolucaoImpresso.detalhe_outros }}</p>
          <p><strong>Data / Hora e Responsável SAP:</strong> {{ termoDevolucaoImpresso.data_rejeicao }} — {{ termoDevolucaoImpresso.responsavel }}</p>
        </div>

        <p class="text-[11px] text-slate-500 italic">
          Assinatura do Portador / Contínuo na Retirada: ____________________________________________________
        </p>

        <div class="flex justify-end gap-2 pt-2">
          <button @click="imprimirJanela" class="bg-rose-700 hover:bg-rose-800 text-white px-4 py-2 rounded-lg font-bold">
            <PrinterIcon class="w-4 h-4 shrink-0" />
            Imprimir Termo de Devolução
          </button>
          <button @click="termoDevolucaoImpresso = null" class="bg-slate-200 text-slate-800 px-4 py-2 rounded-lg font-semibold">
            Fechar
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'
import {
  ArrowPathIcon,
  ArrowUturnLeftIcon,
  BuildingOffice2Icon,
  CheckCircleIcon,
  ClipboardDocumentListIcon,
  DocumentCheckIcon,
  ExclamationTriangleIcon,
  MagnifyingGlassIcon,
  NoSymbolIcon,
  PrinterIcon,
  ShieldCheckIcon,
  TagIcon,
  TruckIcon
} from '@heroicons/vue/24/outline'

const route = useRoute()
const authStore = useAuthStore()
const abaAtiva = ref<'HC' | 'SUS' | 'REJEICOES'>('HC')
const perfilAtivo = ref<string>(
  authStore.isAuthenticated && !authStore.isAdmin && authStore.perfilSap !== 'Visitante (Modo Demo)'
    ? authStore.perfilSap
    : 'Recepcionista'
)
const inputCodigoSolicitacao = ref<string>('')
const solicitacaoEncontrada = ref<any>(null)
const amostrasMarcadas = ref<string[]>([])
const descricoesEditadas = ref<Record<string, string>>({})
const prefixoFiltroSelecionado = ref<string>('')
const estagioEntrada = ref<string>('Peça a Fresco / Formol (Para Macroscopia)')
const observacaoRecepcao = ref<string>('')
const flagNeoplasia = ref<boolean>(false)
const flagUrgente = ref<boolean>(false)
const motivoUrgencia = ref<string>('')
const erroRecebimento = ref<string>('')
const exameRecemGerado = ref<any>(null)
const cardCodigoGerado = ref<HTMLElement | null>(null)

const motivosRejeicao = ref<string[]>([])
const listaRejeicoes = ref<any[]>([])
const modalRejeicaoAberto = ref(false)
const modalReversaoAberto = ref(false)
const exameParaReverter = ref<any>(null)
const erroReversao = ref('')
const formReversao = ref({
  motivo_padrao: '',
  detalhe_outros: ''
})
const etiquetaSelecionadaZPL = ref<any>(null)
const modalFichaAberta = ref(false)
const termoDevolucaoImpresso = ref<any>(null)

const formRejeicao = ref({
  tipo_inconformidade: 'Frasco / Material Físico',
  motivo_padrao: 'Quantidade de frascos divergente da solicitação',
  detalhe_outros: '',
  setor_devolucao: 'Contínuo / Setor Solicitante'
})

interface FrascoSUSItem {
  prefixo_exame: string
  estagio_entrada: string
  descricao_material: string
}

const criarFrascoSUS = (): FrascoSUSItem => ({
  prefixo_exame: 'HP',
  estagio_entrada: 'Peça a Fresco / Formol (Para Macroscopia)',
  descricao_material: ''
})

const examesSUSGerados = ref<any[]>([])

const formSUS = ref({
  cpf: '',
  cns: '',
  nome: '',
  data_nascimento: '',
  municipio_origem: 'Secretaria Municipal de Saúde (SUS)',
  frascos: [criarFrascoSUS()] as FrascoSUSItem[],
  informacoes_clinicas: ''
})
const codigoSolicitacaoReaberturaSUS = ref('')

const adicionarFrascoSUS = () => {
  formSUS.value.frascos.push(criarFrascoSUS())
}

const removerFrascoSUS = (idx: number) => {
  if (formSUS.value.frascos.length > 1) {
    formSUS.value.frascos.splice(idx, 1)
  }
}

const consultarSolicitacaoCSV = async () => {
  erroRecebimento.value = ''
  exameRecemGerado.value = null
  solicitacaoEncontrada.value = null
  amostrasMarcadas.value = []
  descricoesEditadas.value = {}
  prefixoFiltroSelecionado.value = ''

  if (!inputCodigoSolicitacao.value.trim()) {
    erroRecebimento.value = 'Digite ou bipe um número de solicitação válido.'
    return
  }

  try {
    const res = await api.get(`/api/sap/solicitacao/${encodeURIComponent(inputCodigoSolicitacao.value.trim())}`)
    const data = res.data
    solicitacaoEncontrada.value = data
    flagNeoplasia.value = data.suspeita_neoplasia_sugerida
    flagUrgente.value = data.urgente_sugerido
    motivoUrgencia.value = data.urgente_sugerido ? 'Congelação Intraoperatória' : ''

    for (const am of data.amostras) {
      descricoesEditadas.value[am.numero_amostra] = am.descricao_material
    }

    // Se bipou código de 10 dígitos focado em uma amostra específica, seleciona ela; senão, seleciona pendentes do 1º grupo
    if (data.amostra_bipada_foco) {
      amostrasMarcadas.value = [String(data.amostra_bipada_foco)]
    } else if (data.grupos_exame && data.grupos_exame.length) {
      const primeiroGrupoPendente = data.grupos_exame.find((g: any) => !g.ja_recebido) || data.grupos_exame[0]
      selecionarGrupoExame(primeiroGrupoPendente)
    }
  } catch (err: any) {
    erroRecebimento.value = err.response?.data?.detail || 'Erro ao consultar solicitação no AGHU.'
  }
}

const selecionarGrupoExame = (grupo: any) => {
  prefixoFiltroSelecionado.value = grupo.prefixo_sap
  flagUrgente.value = grupo.urgente_padrao
  if (solicitacaoEncontrada.value) {
    amostrasMarcadas.value = solicitacaoEncontrada.value.amostras
      .filter((a: any) => a.prefixo_sap === grupo.prefixo_sap && !a.ja_recebida)
      .map((a: any) => String(a.numero_amostra))
  }
}

const amostrasPendentesEsperadas = computed(() => {
  if (!solicitacaoEncontrada.value?.amostras) return []
  return solicitacaoEncontrada.value.amostras.filter((a: any) => {
    if (a.ja_recebida) return false
    if (prefixoFiltroSelecionado.value && a.prefixo_sap !== prefixoFiltroSelecionado.value) return false
    return true
  })
})

const todasAmostrasSelecionadas = computed(() => {
  const pendentes = amostrasPendentesEsperadas.value
  if (pendentes.length === 0) return false
  return pendentes.every((a: any) => amostrasMarcadas.value.includes(String(a.numero_amostra)))
})

const alternarTodasAmostras = (ev: Event) => {
  const checked = (ev.target as HTMLInputElement).checked
  if (checked) {
    amostrasMarcadas.value = amostrasPendentesEsperadas.value.map((a: any) => String(a.numero_amostra))
  } else {
    amostrasMarcadas.value = []
  }
}

const abrirRejeicaoFaltaAmostra = () => {
  modalRejeicaoAberto.value = true
}

const confirmarRecebimentoHC = async () => {
  erroRecebimento.value = ''
  exameRecemGerado.value = null
  if (!solicitacaoEncontrada.value) return

  try {
    const payload = {
      origem_peca: 'HC',
      codigo_solicitacao: solicitacaoEncontrada.value.codigo_solicitacao,
      amostras_conferidas: amostrasMarcadas.value.map(String),
      descricoes_amostras: descricoesEditadas.value,
      prefixo_exame: prefixoFiltroSelecionado.value || undefined,
      estagio_entrada: estagioEntrada.value,
      urgente: flagUrgente.value,
      motivo_urgencia: motivoUrgencia.value || undefined,
      suspeita_neoplasia: flagNeoplasia.value,
      observacao_recepcao: observacaoRecepcao.value,
      enviar_macroscopia: false,
      perfil_usuario: perfilAtivo.value,
      operador: 'recepcionista.hc'
    }
    const res = await api.post('/api/sap/receber', payload)
    exameRecemGerado.value = res.data.exame
    await consultarSolicitacaoCSV()
    await carregarRejeicoes()
    exameRecemGerado.value = res.data.exame
    await nextTick()
    cardCodigoGerado.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  } catch (err: any) {
    erroRecebimento.value = err.response?.data?.detail || 'Falha ao registrar o recebimento da amostra.'
  }
}

const confirmarRecebimentoSUS = async () => {
  erroRecebimento.value = ''
  exameRecemGerado.value = null
  examesSUSGerados.value = []
  try {
    const dataNascFormatada = /^\d{4}-\d{2}-\d{2}$/.test(formSUS.value.data_nascimento)
      ? formSUS.value.data_nascimento.split('-').reverse().join('/')
      : formSUS.value.data_nascimento

    // Agrupa frascos por (Tipo de Exame + Estágio Físico) para gerar 1 protocolo SAP por combinação distinta
    const grupos = new Map<string, { prefixo_exame: string; estagio_entrada: string; amostras: { numero_amostra: string; descricao_material: string }[] }>()
    formSUS.value.frascos.forEach((fr, i) => {
      const chave = `${fr.prefixo_exame}::${fr.estagio_entrada}`
      if (!grupos.has(chave)) {
        grupos.set(chave, {
          prefixo_exame: fr.prefixo_exame,
          estagio_entrada: fr.estagio_entrada,
          amostras: []
        })
      }
      grupos.get(chave)!.amostras.push({
        numero_amostra: String(grupos.get(chave)!.amostras.length + 1),
        descricao_material: fr.descricao_material.trim() || `Peça Externa SUS (Frasco #${i + 1})`
      })
    })

    const criados: any[] = []
    for (const grupo of grupos.values()) {
      const res = await api.post('/api/sap/receber', {
        origem_peca: 'SUS',
        codigo_solicitacao: codigoSolicitacaoReaberturaSUS.value || undefined,
        prefixo_exame: grupo.prefixo_exame,
        estagio_entrada: grupo.estagio_entrada,
        informacoes_clinicas: formSUS.value.informacoes_clinicas,
        paciente_sus: {
          cpf: formSUS.value.cpf,
          cns: formSUS.value.cns,
          nome: formSUS.value.nome,
          data_nascimento: dataNascFormatada,
          municipio_origem: formSUS.value.municipio_origem
        },
        amostras_sus: grupo.amostras,
        enviar_macroscopia: false,
        perfil_usuario: perfilAtivo.value,
        operador: 'recepcionista.sus'
      })
      criados.push(res.data.exame)
    }

    codigoSolicitacaoReaberturaSUS.value = ''
    await carregarRejeicoes()
    examesSUSGerados.value = criados
    exameRecemGerado.value = criados[0] || null
    await nextTick()
    cardCodigoGerado.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  } catch (err: any) {
    erroRecebimento.value = err.response?.data?.detail || 'Erro ao registrar recebimento externo SUS.'
  }
}

const salvarRejeicao = async () => {
  if (!solicitacaoEncontrada.value) return
  erroRecebimento.value = ''
  try {
    const res = await api.post('/api/sap/rejeicoes', {
      codigo_solicitacao: solicitacaoEncontrada.value.codigo_solicitacao,
      numero_amostra: amostrasMarcadas.value.join(', ') || 'Todas',
      nome_paciente: solicitacaoEncontrada.value.nome_paciente,
      prontuario: solicitacaoEncontrada.value.prontuario,
      origem_unidade: `${solicitacaoEncontrada.value.origem} - ${solicitacaoEncontrada.value.unidade}`,
      tipo_inconformidade: formRejeicao.value.tipo_inconformidade,
      motivo_padrao: formRejeicao.value.motivo_padrao,
      detalhe_outros: formRejeicao.value.detalhe_outros,
      setor_devolucao: formRejeicao.value.setor_devolucao,
      operador: 'recepcionista.hc'
    })
    modalRejeicaoAberto.value = false
    termoDevolucaoImpresso.value = res.data.rejeicao
    await consultarSolicitacaoCSV()
    await carregarRejeicoes()
  } catch (err: any) {
    erroRecebimento.value = err.response?.data?.detail || 'Erro ao registrar rejeição.'
  }
}

const abrirModalReversao = (exame: any) => {
  if (!exame) return
  exameParaReverter.value = exame
  erroReversao.value = ''
  formReversao.value = {
    motivo_padrao: '',
    detalhe_outros: ''
  }
  modalReversaoAberto.value = true
}

const reverterRecebimentoAtual = async (exame: any) => {
  if (!exame) return
  erroReversao.value = ''
  erroRecebimento.value = ''
  if (!formReversao.value.motivo_padrao) {
    erroReversao.value = 'Selecione o motivo da devolução antes de confirmar.'
    return
  }
  if (formReversao.value.motivo_padrao === 'Outros' && !formReversao.value.detalhe_outros.trim()) {
    erroReversao.value = 'Descreva o motivo específico da devolução.'
    return
  }
  try {
    const res = await api.post('/api/sap/reverter-recebimento', {
      exame_id: exame.id,
      codigo_sap: exame.codigo_sap,
      motivo_padrao: formReversao.value.motivo_padrao,
      detalhe_outros: formReversao.value.detalhe_outros.trim() || undefined,
      operador: 'recepcionista.hc'
    })
    modalReversaoAberto.value = false
    exameParaReverter.value = null
    exameRecemGerado.value = null
    termoDevolucaoImpresso.value = res.data.termo_devolucao
    if (inputCodigoSolicitacao.value) {
      await consultarSolicitacaoCSV()
    }
    await carregarRejeicoes()
  } catch (err: any) {
    erroReversao.value = err.response?.data?.detail || 'Não foi possível reverter o recebimento.'
  }
}

const confirmarEnvioParaMacro = async (exame: any) => {
  if (!exame) return
  erroRecebimento.value = ''
  try {
    const res = await api.post('/api/sap/confirmar-envio-macro', {
      exame_id: exame.id,
      codigo_sap: exame.codigo_sap,
      perfil_usuario: perfilAtivo.value,
      operador: 'recepcionista.hc'
    })
    exameRecemGerado.value = res.data.exame
    await nextTick()
    cardCodigoGerado.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  } catch (err: any) {
    erroRecebimento.value = err.response?.data?.detail || 'Não foi possível confirmar o envio para a Macroscopia.'
  }
}

const parseDataHoraBR = (valor?: string): number => {
  if (!valor) return Number.MAX_SAFE_INTEGER
  const m = valor.match(/^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(\d{2}):(\d{2}))?/)
  if (m) {
    const [, dd, mm, yyyy, hh = '00', min = '00'] = m
    return new Date(Number(yyyy), Number(mm) - 1, Number(dd), Number(hh), Number(min)).getTime()
  }
  return Number.MAX_SAFE_INTEGER
}

const carregarRejeicoes = async () => {
  try {
    const res = await api.get('/api/sap/rejeicoes', { params: { incluir_superadas: false } })
    listaRejeicoes.value = (res.data.rejeicoes || [])
      .filter((r: any) => !r.superada)
      .sort((a: any, b: any) => {
        const diff = parseDataHoraBR(a.data_rejeicao) - parseDataHoraBR(b.data_rejeicao)
        if (diff !== 0) return diff
        return (a.id ?? 0) - (b.id ?? 0)
      })
  } catch {
    // ignore
  }
}

const abrirAmostraRejeitada = async (rej: any) => {
  if (!rej) return
  erroRecebimento.value = ''
  exameRecemGerado.value = null
  const cod = String(rej.codigo_solicitacao || '')
  if (cod.startsWith('SUS-')) {
    abaAtiva.value = 'SUS'
    codigoSolicitacaoReaberturaSUS.value = cod
    formSUS.value.nome = rej.nome_paciente || ''
    const pront = String(rej.prontuario || '')
    if (pront.startsWith('CNS:')) {
      const doc = pront.replace('CNS:', '').trim()
      if (doc.length >= 15) {
        formSUS.value.cns = doc
      } else if (doc !== 'SUS') {
        formSUS.value.cpf = doc
      }
    }
    window.scrollTo({ top: 0, behavior: 'smooth' })
    return
  }

  abaAtiva.value = 'HC'
  inputCodigoSolicitacao.value = cod
  await consultarSolicitacaoCSV()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const imprimirJanela = () => {
  window.print()
}

onMounted(async () => {
  try {
    const resMot = await api.get('/api/sap/motivos-rejeicao')
    motivosRejeicao.value = resMot.data.motivos
  } catch {
    motivosRejeicao.value = ['Quantidade de frascos divergente da solicitação', 'Amostra sem formol / fixador inadequado', 'Outros']
  }
  await carregarRejeicoes()
  if (route.query.solicitacao) {
    inputCodigoSolicitacao.value = String(route.query.solicitacao)
    await consultarSolicitacaoCSV()
  }
})
</script>
