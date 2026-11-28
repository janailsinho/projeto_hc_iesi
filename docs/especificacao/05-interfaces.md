# Interfaces e Estratégia de Integração — SISPATO (HC-UFPE / EBSERH)

## 1. Visão Geral da Estratégia de Integração
O **SISPATO** foi projetado sob uma arquitetura de **Conectividade Híbrida e Multi-Provedor (Strategy / Provider Pattern)**, estabelecida pelo Setor de Tecnologia da Informação e Saúde Digital (**SETISD / HC-UFPE**). Essa estratégia garante que o sistema opere de forma **não intrusiva** em relação ao **AGHU (Aplicativo de Gestão para Hospitais Universitários)** — respeitando a regra institucional de que o banco de dados do AGHU é **exclusivamente somente-leitura (`Read-Only`)** para sistemas satélites (`RF051–RF053`, `RNF012`) —, enquanto mantém toda a rastreabilidade operacional, subprodutos laboratoriais e trilhas de auditoria em um banco de dados transacional próprio da aplicação.

---

## 2. Frentes de Integração e Como Estão Sendo Implementadas

### 2.1. Integração com o Banco de Dados do AGHU (Padrão Multi-Provedor: PostgreSQL Slave + CSV Fallback)
- **Estratégia Adotada**: Para permitir tanto o desenvolvimento/homologação fora da rede interna do hospital quanto a operação em produção conectada ao banco replicado (**AGHU Slave PostgreSQL**), a camada de acesso a dados foi desacoplada em `Providers` (`src/providers/`).
- **Como Está Sendo Implementada**:
  1. **Consulta Estruturada da View do AGHU (`vw_solicitacao_atualizado.csv` / PostgreSQL)**:
     - O provedor [`SapCsvProvider`](../../src/providers/implementations/sap_csv_provider.py) (em ambiente local/nuvem de homologação) e o conector assíncrono `DatabaseManager` via `asyncpg`/`SQLAlchemy` (`src/resources/database.py` com `POSTGRES_DSN`) fornecem exatamente a mesma estrutura de colunas extraída da view de solicitações do AGHU (`codigo_solicitacao`, `numero_amostra`, `cod_status_item`, `status_item_exame`, `data_solicitacao`, `nome_paciente`, `data_nascimento`, `prontuario`, `especialidade`, `convenio`, `origem`, `unidade`, `codigo_lab`, `informacoes_clinica`, `sigla_exame`, `nome_exame`, `descricao_material`), filtrada pelos códigos de laboratório da Anatomia Patológica (`207`, `205`, `209`, `139`).
  2. **Cache Inteligente com Invalidação por Modificação (`mtime`)**:
     - O `SapCsvProvider` utiliza leitura indexada por cabeçalho (`csv.DictReader` com `utf-8-sig`) e mantém as **63.953 linhas de amostras (21.176 solicitações únicas)** pré-processadas em memória RAM no controller ([`sap_controller.py`](../../src/controllers/sap_controller.py)), reduzindo o tempo de resposta da API para menos de **50 ms** (cumprindo `RNF006` e `RNF007`) e evitando sobrecarga de queries repetitivas no banco do AGHU.
  3. **Cruzamento em Tempo Real (AGHU Somente-Leitura + SQLite Local Transacional)**:
     - Quando a recepcionista consulta ou bipa uma solicitação (`GET /api/sap/solicitacao/{codigo}`), o `sap_controller` busca os dados clínicos e cadastrais do AGHU e os cruza em tempo real com as tabelas transacionais locais do SISPATO (`sap_exames`, `sap_amostras_frascos`, `sap_rejeicoes`, `sap_cassetes`, `sap_blocos`, `sap_laminas`, `sap_complementos` e `sap_movimentacoes` em `data/app.db`).
     - Caso uma mesma solicitação do AGHU contenha exames de naturezas distintas (ex.: amostra 1 de Histopatológico `APECR/HP` e amostra 2 de Imuno-histoquímica `IMUHI/IHQ`), o integrador separa automaticamente os subgrupos de exame, permitindo recepção e geração de códigos independentes (`HP-2026-NNN` e `IHQ-2026-NNN`) vinculados entre si.

### 2.2. Integração de Autenticação Corporativa (Active Directory / LDAP EBSERH + RBAC Local)
- **Estratégia Adotada**: Modelo híbrido em 2 etapas (Autenticação corporativa no AD da rede `EBSERHNET` + Autorização e controle de perfis RBAC no banco local).
- **Como Está Sendo Implementada**:
  - No módulo [`src/auth/auth.py`](../../src/auth/auth.py), a classe `AuthHandler` seleciona dinamicamente entre `ActiveDirectoryAuthProvider` (via biblioteca `ldap3`, quando a variável `AD_URL` está configurada no servidor do HC-UFPE) e `MockAuthProvider` (para testes e validação em ambiente acadêmico/homologação).
  - A sessão utiliza **JWT (JSON Web Tokens)** para as chamadas da API REST combinado com **Refresh Tokens armazenados em Cookies `HttpOnly`** e controle de expiração por inatividade no frontend (`RF001–RF004`, `RNF002`), segregando as permissões dos 5 perfis operacionais: *Recepcionista*, *Macroscopista*, *Técnico de Laboratório*, *Residente* e *Médico Patologista*.

### 2.3. Integração com Periféricos de Hardware de Bancada (Leitores Código de Barras/QR Code e Impressoras Térmicas)
- **Estratégia Adotada**: Integração direta sem dependência de drivers proprietários nas estações de trabalho (`RF010`, `RF016`, `RF027`, `RF054–RF055`, `RNF016–RNF017`).
- **Como Está Sendo Implementada**:
  1. **Leitores Ópticos / Pistolas USB HID (`7` ou `10` dígitos e QR Code)**:
     - Os campos de busca da Recepção, Macroscopia, Processamento Técnico, Microscopia e Visão Unificada capturam eventos de teclado rápido (`@keyup.enter`) emitidos pelas pistolas leitoras USB HID do hospital.
     - O parser `_interpretar_codigo_bipado()` no backend reconhece automaticamente tanto o padrão de **10 dígitos das etiquetas do AGHU** (onde os 7 primeiros dígitos identificam o `codigo_solicitacao` e os 3 últimos identificam o `numero_amostra`, ex.: `1479377001` → Solicitação `1479377`, Amostra `001`) quanto os **QR Codes internos gerados pelo SISPATO** para cada subproduto (`SAP-QR-...`, `CAS-...`, `BLK-...`, `LAM-...`).
  2. **Impressoras Térmicas Zebra e Argox (Geração Nativa de Comandos ZPL II)**:
     - A função `gerar_zpl_etiqueta()` no `sap_controller.py` gera código nativo **ZPL II (`^XA ... ^XZ`)** com QR Code (`^BQ`) e Código de Barras (`^BC`) resistentes a xilol, formol e parafina, obedecendo à **Norma Zero de Segurança do Paciente do HC-UFPE** (imprimindo obrigatoriamente dois identificadores do paciente: Nome e Prontuário/Data de Nascimento, além do número da amostra e código SAP) e permitindo reimpressão individual de qualquer frasco, cassete ou lâmina por estação configurada na tabela `sap_impressoras_estacao`.

### 2.4. Integração Frontend ↔ Backend e Arquitetura de Deploy Contínuo (Vercel + Render)
- **Estratégia Adotada**: Comunicação cliente-servidor desacoplada via API RESTful JSON (`FastAPI` assíncrono no backend e `Vue 3 + TypeScript + Pinia + Axios` no frontend).
- **Como Está Sendo Implementada**:
  - O serviço centralizado [`frontend/src/services/api.ts`](../../frontend/src/services/api.ts) gerencia interceptadores de token JWT, renovação automática de sessão (`401 Refresh Queue`) e roteamento híbrido de ambiente:
    - **Ambiente Local (`localhost:5173`)**: utiliza o proxy reverso do Vite (`vite.config.ts`) para redirecionar chamadas `/api/*` ao servidor Uvicorn local (`127.0.0.1:8000`).
    - **Ambiente de Produção em Nuvem (`Vercel` + `Render`)**: o frontend hospedado na **Vercel** comunica-se via HTTPS/TLS (`RNF001`) com a API containerizada no **Render** (`https://sispata-api-mhzb.onrender.com`), contando com mecanismo de *retry* automático (`RNF013`) no painel para absorver a inicialização (*cold start*) do servidor e cabeçalhos estritos de segurança HTTP (`X-Content-Type-Options`, `X-Frame-Options`, `Cache-Control: no-store`).
