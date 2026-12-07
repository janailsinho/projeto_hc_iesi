"""
Testes de Integração de Ponta a Ponta do SISPATO / SAP (RF001 a RF055)
======================================================================
Valida todo o fluxo operacional da Anatomia Patológica do HC-UFPE:
- Recepção HC (AGHU) com bipador de 10 dígitos e solicitações mistas (HP + IHQ)
- Rejeição / Não conformidade e superação preservando histórico
- Recepção Externa SUS com cadastro e verificação de duplicidade por CPF/CNS
- Macroscopia (frasco -> cassetes 1:N -> envio ao processamento)
- Processamento Técnico (tecidos -> blocos 1:N -> corte -> lâminas 1:N -> coloração -> envio microscopia -> arquivo)
- Microscopia (laudo prévio do residente -> revisão patologista -> complemento IHQ -> liberação -> arquivo)
- Visão Unificada (Árvore Hierárquica por QR Code), Acervo Científico (CSV) e Impressoras Zebra/Argox
"""


async def _init_test_db(db, base):
    async with db.engine.begin() as conn:
        await conn.run_sync(base.metadata.create_all)


def test_fluxo_completo_sap_ponta_a_ponta(client, monkeypatch, tmp_path):
    # Usa banco SQLite isolado para tornar o teste idempotente em múltiplas execuções
    from src.resources.database import DatabaseManager, Base
    import asyncio

    test_db = DatabaseManager(f"sqlite+aiosqlite:///{tmp_path}/test_sap.db")
    asyncio.run(_init_test_db(test_db, Base))
    monkeypatch.setattr(client.app.state, "app_db", test_db, raising=False)

    # 1. Consulta com código de 10 dígitos do bipador HID (7 dígitos solicitação + 3 dígitos amostra)
    res_bip = client.get("/api/sap/solicitacao/1479377001")
    assert res_bip.status_code == 200
    dados_bip = res_bip.json()
    assert dados_bip["codigo_solicitacao"] == "1479377"
    assert dados_bip["amostra_bipada_foco"] == "1"
    assert dados_bip["total_amostras"] == 2

    # 2. Registra uma rejeição / não conformidade antes do recebimento
    res_rej = client.post(
        "/api/sap/rejeicoes",
        json={
            "codigo_solicitacao": "1479377",
            "numero_amostra": "1",
            "nome_paciente": dados_bip["nome_paciente"],
            "prontuario": dados_bip["prontuario"],
            "tipo_inconformidade": "Frasco / Material Físico",
            "motivo_padrao": "Quantidade de frascos divergente da solicitação",
            "operador": "rodolfo.recepcao",
        },
    )
    assert res_rej.status_code == 200
    assert res_rej.json()["rejeicao"]["superada"] is False

    # 2.5. Testa os catálogos validados na Reunião 2 (Máscaras, Colorações Especiais, Anticorpos IHQ e 9 Profissionais)
    res_cat = client.get("/api/sap/catalogos-laboratorio")
    assert res_cat.status_code == 200
    cat_data = res_cat.json()
    assert len(cat_data["mascaras_macroscopia"]) >= 5
    assert len(cat_data["equipe_macroscopia"]) == 9
    assert "HER2" in cat_data["anticorpos_ihq"]

    # 3. Recebe a solicitação 1479377, testa a reversão de recebimento na recepção (antes da macroscopia) e recebe novamente
    res_rec_temp = client.post(
        "/api/sap/receber",
        json={
            "origem_peca": "HC",
            "codigo_solicitacao": "1479377",
            "amostras_conferidas": ["1", "2"],
            "operador": "rodolfo.recepcao",
        },
    )
    assert res_rec_temp.status_code == 200
    res_rev = client.post(
        "/api/sap/reverter-recebimento",
        json={
            "exame_id": res_rec_temp.json()["exame"]["id"],
            "motivo_padrao": "Falta de descrição do material no frasco ou na requisição",
            "operador": "rodolfo.recepcao",
        },
    )
    assert res_rev.status_code == 200
    assert "termo_devolucao" in res_rev.json()

    # Recebe definitivamente a solicitação 1479377 após retorno corrigido
    res_rec = client.post(
        "/api/sap/receber",
        json={
            "origem_peca": "HC",
            "codigo_solicitacao": "1479377",
            "amostras_conferidas": ["1", "2"],
            "descricoes_amostras": {
                "1": "PRODUTO DE RETOSSIGMOIDECTOMIA",
                "2": "AMPLIAÇÃO DE MARGEM PROXIMAL",
            },
            "suspeita_neoplasia": True,
            "operador": "rodolfo.recepcao",
        },
    )
    assert res_rec.status_code == 200
    exame_gerado = res_rec.json()["exame"]
    exame_id = exame_gerado["id"]
    codigo_sap = exame_gerado["codigo_sap"]
    assert codigo_sap.startswith("HP-")
    assert len(exame_gerado["etiquetas_frascos"]) == 2
    assert "^XA" in exame_gerado["etiquetas_frascos"][0]["zpl"]
    assert len(exame_gerado["ficha_trabalho"]["amostras"]) == 2

    # 3.5. Retirada autenticada na recepção com login e senha do técnico + atribuição na Macroscopia (Reunião 2 págs. 19-24)
    res_ret = client.post(
        "/api/sap/macroscopia/retirada-atribuicao",
        json={
            "exame_id": exame_id,
            "login_tecnico": "tecnico.macro1",
            "senha_tecnico": "123456",
            "atribuido_para": "residente.r1_a",
        },
    )
    assert res_ret.status_code == 200
    assert res_ret.json()["exame"]["retirado_por"] == "tecnico.macro1"
    assert res_ret.json()["exame"]["atribuido_para"] == "residente.r1_a"

    # 4. Macroscopia: identifica frasco, aplica máscara, gera 2 cassetes (A e B) com Coloração Especial (Giemsa/GIM)
    qr_frasco_1 = exame_gerado["etiquetas_frascos"][0]["qr_code"]
    res_id_macro = client.post(
        "/api/sap/macroscopia/identificar",
        json={"codigo": qr_frasco_1, "operador": "residente.r1_a"},
    )
    assert res_id_macro.status_code == 200
    frasco_1_id = res_id_macro.json()["exame"]["arvore_subprodutos"][0]["id"]
    frasco_2_id = res_id_macro.json()["exame"]["arvore_subprodutos"][1]["id"]

    res_reg_macro = client.post(
        "/api/sap/macroscopia/registrar",
        json={
            "exame_id": exame_id,
            "frasco_id": frasco_1_id,
            "mascara_macroscopia": "peca_cirurgica_oncologica",
            "descricao_macroscopica": "Segmento de retossigmoide medindo 18 cm com lesão vegetante.",
            "quantidade_cassetes": 2,
            "quantidade_fragmentos": "5",
            "coloracao_especial": "Giemsa (GIM) — Pesquisa de H. pylori (Gera HE + GIM)",
            "descricao_fragmentos": "Lesão central e margem",
            "operador": "res.ana",
        },
    )
    assert res_reg_macro.status_code == 200
    assert [c["sigla_cassete"] for c in res_reg_macro.json()["cassetes_gerados"]] == ["A", "B"]

    # Amostra 2 deve começar automaticamente na letra sequencial 'C' (Reunião 2 pág. 27)
    res_reg_macro_2 = client.post(
        "/api/sap/macroscopia/registrar",
        json={
            "exame_id": exame_id,
            "frasco_id": frasco_2_id,
            "descricao_macroscopica": "Idem à amostra 1 (Margem proximal).",
            "quantidade_cassetes": 1,
            "quantidade_fragmentos": "Vários (>10 fragmentos)",
            "operador": "res.ana",
        },
    )
    assert res_reg_macro_2.status_code == 200
    assert res_reg_macro_2.json()["cassetes_gerados"][0]["sigla_cassete"] == "C"

    res_env_proc = client.post(
        "/api/sap/macroscopia/enviar-processamento",
        json={"exame_id": exame_id, "operador": "macro.silvana"},
    )
    assert res_env_proc.status_code == 200
    assert res_env_proc.json()["exame"]["etapa_atual"] == "Processamento Técnico"

    # 5. Processamento Técnico: tecidos -> blocos -> corte/lâminas -> coloração -> envio microscopia -> arquivo blocos
    for acao in [
        "INICIAR_PROCESSAMENTO",
        "GERAR_BLOCOS",
        "CORTE_GERAR_LAMINAS",
        "COLORACAO_E_LIBERACAO",
        "ENVIAR_MICROSCOPIA",
        "ARQUIVAR_BLOCOS",
    ]:
        res_p = client.post(
            "/api/sap/processamento/executar",
            json={
                "exame_id": exame_id,
                "acao_processamento": acao,
                "quantidade_blocos": 1,
                "quantidade_laminas": 2,
                "operador": "tecnico.histologia",
            },
        )
        assert res_p.status_code == 200

    visao_proc = res_p.json()["exame"]
    assert visao_proc["etapa_atual"] == "Microscopia"
    assert visao_proc["quantidade_blocos"] == 3
    # Cassetes A e B tinham Giemsa especial (2 lâminas HE + 1 extra cada), totalizando >= 6 lâminas
    assert visao_proc["quantidade_laminas"] >= 6

    # 6. Microscopia: Painel de Anticorpos IHQ, bloqueio de liberação para Residente (403) e liberação pelo Staff
    res_painel_ihq = client.post(
        "/api/sap/microscopia/executar",
        json={
            "exame_id": exame_id,
            "acao_microscopia": "SALVAR_PAINEL_ANTICORPOS_IHQ",
            "painel_anticorpos": [
                {"anticorpo": "HER2", "resultado": "Positivo Forte (3+)", "observacao": "Membrana completa"},
                {"anticorpo": "p63", "resultado": "Negativo", "observacao": ""},
            ],
            "diagnostico_associado": "Adenocarcinoma de Retossigmoide",
            "perfil": "Residente",
            "operador": "res.ana",
        },
    )
    assert res_painel_ihq.status_code == 200
    assert len(res_painel_ihq.json()["exame"]["painel_anticorpos"]) == 2

    # Residente tentando liberar deve receber 403 Forbidden (Reunião 2 págs. 10-11)
    res_lib_bloqueada = client.post(
        "/api/sap/microscopia/executar",
        json={
            "exame_id": exame_id,
            "acao_microscopia": "LIBERAR_EXAME",
            "perfil": "Residente",
            "operador": "res.ana",
        },
    )
    assert res_lib_bloqueada.status_code == 403
    res_lp = client.post(
        "/api/sap/microscopia/executar",
        json={
            "exame_id": exame_id,
            "acao_microscopia": "SALVAR_LAUDO_PREVIO",
            "laudo_previo": "Adenocarcinoma tubular invasivo moderadamente diferenciado.",
            "diagnostico_associado": "Adenocarcinoma de Retossigmoide",
            "operador": "residente.patologia",
        },
    )
    assert res_lp.status_code == 200
    assert "Pré-laudado" in res_lp.json()["exame"]["status_pre_laudo"]

    res_comp = client.post(
        "/api/sap/microscopia/executar",
        json={
            "exame_id": exame_id,
            "acao_microscopia": "SOLICITAR_COMPLEMENTO",
            "tipo_pedido": "IHQ",
            "marcadores": "MLH1, MSH2, MSH6, PMS2",
            "justificativa": "Pesquisa de instabilidade de microssatélites",
            "operador": "dra.jaque",
        },
    )
    assert res_comp.status_code == 200
    assert res_comp.json()["exame"]["complementos"][0]["exame_ihq_gerado"].startswith("IHQ-")

    res_lib = client.post(
        "/api/sap/microscopia/executar",
        json={
            "exame_id": exame_id,
            "acao_microscopia": "LIBERAR_EXAME",
            "operador": "dra.jaque",
        },
    )
    assert res_lib.status_code == 200
    assert res_lib.json()["exame"]["concluido"] is True

    # 7. Rastreabilidade por QR Code de uma lâmina (RF041)
    qr_lamina = res_lib.json()["exame"]["arvore_subprodutos"][0]["cassetes"][0]["blocos"][0]["laminas"][0]["qr_code"]
    res_rast = client.get(f"/api/sap/rastreabilidade/{qr_lamina}")
    assert res_rast.status_code == 200
    assert res_rast.json()["exame"]["codigo_sap"] == codigo_sap
    assert res_rast.json()["exame"]["rejeicoes_historico"][0]["superada"] is True

    # 8. Recepção Externa SUS com verificação de CPF/CNS (RF005, RF006)
    res_sus = client.post(
        "/api/sap/receber",
        json={
            "origem_peca": "SUS",
            "prefixo_exame": "CCV",
            "paciente_sus": {
                "nome": "MARIA DO CARMO SILVA",
                "cpf": "12345678909",
                "cns": "700009876543210",
                "data_nascimento": "10/05/1982",
                "municipio_origem": "Prefeitura do Recife",
            },
            "amostras_sus": [{"numero_amostra": "1", "descricao_material": "Esfregaço Cérvico-Vaginal"}],
        },
    )
    assert res_sus.status_code == 200
    assert res_sus.json()["exame"]["codigo_sap"].startswith("CCV-")

    # 9. Busca no Acervo Científico e Exportação CSV (RF044-RF050) + Impressoras (RF054-RF055)
    res_acervo = client.get("/api/sap/acervo?marcador_complemento=MLH1")
    assert res_acervo.status_code == 200
    assert res_acervo.json()["total_encontrado"] >= 1

    res_csv = client.get("/api/sap/acervo/exportar-csv?diagnostico=Adenocarcinoma")
    assert res_csv.status_code == 200
    assert "Adenocarcinoma" in res_csv.text

    res_imp = client.get("/api/sap/impressoras")
    assert res_imp.status_code == 200
    assert len(res_imp.json()["impressoras"]) == 4
