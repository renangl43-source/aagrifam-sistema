import streamlit as st
import pandas as pd
from datetime import date
from streamlit_gsheets import GSheetsConnection

# -----------------------------------------------------------------------------
# CONFIGURAÇÃO VISUAL DA PÁGINA
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Sistema AAGRIFAM", page_icon="🌾", layout="wide")

st.markdown("""
    <style>
    .main-title {font-size:26px; font-weight:bold; color:#1B365D;}
    .sub-title {font-size:15px; color:#555555;}
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🌾 Sistema Integrado de Gestão Multicontratos - AAGRIFAM</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Associação da Agricultura Familiar de Colorado | PNAE, CONAB, Prefeitura e SEAB</div>', unsafe_allow_html=True)
st.divider()

COLUNAS_BASE = [
    "Mês", "Data", "Contrato", "Romaneio", "Produtor", 
    "Estabelecimento", "Produto", "Qtd", "Unidade", 
    "Valor_Unitario", "Valor_Total", "Status_Orgao", "Status_Repasse"
]

# -----------------------------------------------------------------------------
# CONEXÃO COM GOOGLE SHEETS VIA STREAMLIT
# -----------------------------------------------------------------------------
try:
    conn = st.connection("gsheets", type=GSheetsConnection)
except Exception:
    conn = None

def converter_para_float(serie):
    """Converte séries contendo moeda/texto/float para float numérico limpo."""
    def limpar(val):
        if pd.isna(val):
            return 0.0
        if isinstance(val, (int, float)):
            return round(float(val), 2)
        s = str(val).replace("R$", "").replace(" ", "").strip()
        if "," in s:
            s = s.replace(".", "").replace(",", ".")
        try:
            return round(float(s), 2)
        except:
            return 0.0
    return serie.apply(limpar)

def carregar_dados_nuvem():
    """Carrega os dados das abas da Planilha do Google com higienização numérica."""
    if conn is not None:
        try:
            df_rom = conn.read(worksheet="Romaneios", ttl=0)
            df_prod = conn.read(worksheet="Produtores", ttl=0)
            df_precos = conn.read(worksheet="Produtos", ttl=0)
            df_param = conn.read(worksheet="Parametros", ttl=0)
            
            lista_p = df_prod["Nome"].dropna().tolist() if not df_prod.empty and "Nome" in df_prod.columns else []
            taxa_val = float(df_param.iloc[0]["Taxa_Adm_Pct"]) if not df_param.empty and "Taxa_Adm_Pct" in df_param.columns else 10.0
            
            for col in COLUNAS_BASE:
                if col not in df_rom.columns:
                    df_rom[col] = None
                    
            df_rom = df_rom[COLUNAS_BASE].copy()
            
            # Sanitização estrita de colunas numéricas ao ler do Google Sheets
            for col_num in ["Qtd", "Valor_Unitario", "Valor_Total"]:
                df_rom[col_num] = converter_para_float(df_rom[col_num])
                
            return df_rom, lista_p, df_precos, taxa_val
        except Exception:
            pass

    lista_p = [
        "VALDIR GUINAMI", "ÉLINA GUINAMI", "JOSÉ MOYA", "FERNANDA BAGATELI",
        "ÉLEN GUINAMI", "MARIA JOSE", "MARIA RITA", "IVONE", "MILTON PAZINI",
        "CAROLINA MOYA", "LUCÍDIO"
    ]
    df_precos = pd.DataFrame([
        {"Contrato": "CONAB", "Produto": "Abobrinha", "Unidade": "Kg", "Preco_Unitario": 5.41},
        {"Contrato": "CONAB", "Produto": "Milho Verde", "Unidade": "Kg", "Preco_Unitario": 7.90},
        {"Contrato": "PNAE / FUNDEPAR", "Produto": "Alface", "Unidade": "Maço", "Preco_Unitario": 9.94},
        {"Contrato": "PNAE / FUNDEPAR", "Produto": "Banana", "Unidade": "Kg", "Preco_Unitario": 4.82},
        {"Contrato": "PREFEITURA", "Produto": "Alface", "Unidade": "Maço", "Preco_Unitario": 6.20},
        {"Contrato": "PREFEITURA", "Produto": "Cheiro Verde", "Unidade": "Maço", "Preco_Unitario": 9.73},
        {"Contrato": "SEAB", "Produto": "Cenoura", "Unidade": "Kg", "Preco_Unitario": 4.80},
    ])
    df_rom = pd.DataFrame(columns=COLUNAS_BASE)
    taxa_val = 10.0
    return df_rom, lista_p, df_precos, taxa_val

def salvar_dados_nuvem():
    """Salva os dados nas abas do Google Sheets garantindo formatos válidos."""
    if conn is not None:
        try:
            for col_num in ["Qtd", "Valor_Unitario", "Valor_Total"]:
                st.session_state.base_romaneios[col_num] = converter_para_float(st.session_state.base_romaneios[col_num])
                
            conn.update(worksheet="Romaneios", data=st.session_state.base_romaneios)
            df_prod_salvar = pd.DataFrame({"Nome": sorted(list(set(st.session_state.lista_produtores)))})
            conn.update(worksheet="Produtores", data=df_prod_salvar)
            conn.update(worksheet="Produtos", data=st.session_state.tabela_precos)
            df_param_salvar = pd.DataFrame([{"Taxa_Adm_Pct": st.session_state.taxa_adm_pct}])
            conn.update(worksheet="Parametros", data=df_param_salvar)
            st.toast("☁️ Dados sincronizados no Google Sheets!", icon="✅")
        except Exception as e:
            st.error(f"Erro ao salvar na nuvem: {e}")

# Inicialização da sessão
if "base_romaneios" not in st.session_state:
    rom, prod, prec, tax = carregar_dados_nuvem()
    st.session_state.base_romaneios = rom
    st.session_state.lista_produtores = prod
    st.session_state.tabela_precos = prec
    st.session_state.taxa_adm_pct = tax

# -----------------------------------------------------------------------------
# MENU LATERAL
# -----------------------------------------------------------------------------
st.sidebar.title("📌 AAGRIFAM Cloud")
contrato_global = st.sidebar.selectbox("Filtrar Visão por Contrato", ["TODOS", "CONAB", "PNAE / FUNDEPAR", "PREFEITURA", "SEAB"])
st.sidebar.divider()
st.sidebar.caption(f"⚙️ Taxa Adm. Atual: **{st.session_state.taxa_adm_pct:.1f}%**")

# -----------------------------------------------------------------------------
# ABAS DO SISTEMA
# -----------------------------------------------------------------------------
tab_romaneio, tab_upload, tab_espelho_nf, tab_financeiro, tab_relatorios, tab_cadastros = st.tabs([
    "📝 Novo Romaneio",
    "📤 Importar Planilha",
    "📄 Espelho de NF",
    "🏛️ Controle Financeiro",
    "📊 Dashboards & Relatórios",
    "⚙️ Central de Cadastros"
])

# =============================================================================
# ABA 1: ROMANEIO MANUAL
# =============================================================================
with tab_romaneio:
    st.subheader("Lançamento Manual de Romaneio")
    
    col_a, col_b, col_c = st.columns(3)
    c_rom = col_a.selectbox("Contrato", ["CONAB", "PNAE / FUNDEPAR", "PREFEITURA", "SEAB"])
    num_rom = col_b.text_input("Nº do Romaneio", "101")
    data_ent = col_c.date_input("Data da Entrega", date.today())
    
    col_d, col_e, col_f = st.columns(3)
    produtor_sel = col_d.selectbox("Produtor Rural", sorted(st.session_state.lista_produtores))
    estab_nome = col_e.text_input("Estabelecimento Destino", "HOSPITAL")
    mes_ref = col_f.selectbox("Mês de Referência", ["JULHO/2026", "AGOSTO/2026", "SETEMBRO/2026"])
    
    st.divider()
    
    prods_contrato = st.session_state.tabela_precos[st.session_state.tabela_precos["Contrato"] == c_rom]
    
    if prods_contrato.empty:
        st.warning(f"Nenhum produto cadastrado para o contrato **{c_rom}**.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        prod_item = c1.selectbox("Produto", prods_contrato["Produto"].unique())
        
        info_prod = prods_contrato[prods_contrato["Produto"] == prod_item].iloc[0]
        unid_item = info_prod["Unidade"]
        preco_item = float(info_prod["Preco_Unitario"])
        
        c2.text_input("Unidade", value=unid_item, disabled=True)
        c3.text_input("Preço Unit.", value=f"R$ {preco_item:.2f}", disabled=True)
        qtd_item = c4.number_input("Quantidade Entregue", min_value=0.1, value=10.0, step=1.0)
        
        v_total_item = round(qtd_item * preco_item, 2)
        st.info(f"💰 **Valor Total do Item:** R$ {v_total_item:,.2f}")
        
        if st.button("🚀 Salvar Romaneio Manual"):
            novo_rom_df = pd.DataFrame([{
                "Mês": mes_ref, "Data": str(data_ent), "Contrato": c_rom, "Romaneio": str(num_rom),
                "Produtor": produtor_sel, "Estabelecimento": estab_nome.upper(), "Produto": prod_item,
                "Qtd": round(float(qtd_item), 2), "Unidade": unid_item, 
                "Valor_Unitario": round(float(preco_item), 2), 
                "Valor_Total": round(float(v_total_item), 2),
                "Status_Orgao": "PENDENTE", "Status_Repasse": "AGUARDANDO ÓRGÃO"
            }])
            st.session_state.base_romaneios = pd.concat([st.session_state.base_romaneios, novo_rom_df], ignore_index=True)
            salvar_dados_nuvem()
            st.success("Romaneio salvo na nuvem!")
            st.rerun()

# =============================================================================
# ABA 2: IMPORTAR PLANILHAS
# =============================================================================
with tab_upload:
    st.subheader("📤 Importação Automática de Planilhas Excel")
    
    tipo_contrato_upload = st.selectbox(
        "Selecione o Modelo / Contrato da Planilha",
        ["CONAB", "PNAE / FUNDEPAR", "PREFEITURA", "SEAB (Em breve)"]
    )
    
    arquivo_enviado = st.file_uploader("Arraste ou selecione o arquivo Excel (.xlsx ou .xlsm)", type=["xlsx", "xlsm"])
    
    if arquivo_enviado is not None:
        try:
            excel_file = pd.ExcelFile(arquivo_enviado)
            aba_alvo = "ARMAZENAMENTO" if "ARMAZENAMENTO" in excel_file.sheet_names else excel_file.sheet_names[0]
            st.info(f"ℹ️ Lendo a aba: **{aba_alvo}**")

            # CONAB / FUNDEPAR
            if tipo_contrato_upload in ["CONAB", "PNAE / FUNDEPAR"]:
                df_up = pd.read_excel(excel_file, sheet_name=aba_alvo)
                st.write("🔍 **Pré-visualização:**")
                st.dataframe(df_up.head(5), use_container_width=True)
                
                if st.button(f"⚡ Processar e Importar {tipo_contrato_upload}"):
                    cols_up = [str(c).strip().upper() for c in df_up.columns]
                    df_up.columns = cols_up
                    
                    df_novos = pd.DataFrame()
                    df_novos["Mês"] = df_up.iloc[:, 0].astype(str)
                    df_novos["Data"] = df_up.iloc[:, 1].astype(str)
                    df_novos["Romaneio"] = df_up.iloc[:, 2].astype(str)
                    df_novos["Estabelecimento"] = df_up.iloc[:, 3].astype(str).str.upper()
                    df_novos["Produtor"] = df_up.iloc[:, 4].astype(str).str.strip().str.upper()
                    df_novos["Produto"] = df_up.iloc[:, 5].astype(str).str.strip().str.title()
                    
                    df_novos["Qtd"] = converter_para_float(df_up.iloc[:, 6])
                    df_novos["Valor_Unitario"] = converter_para_float(df_up.iloc[:, 7])
                    df_novos["Valor_Total"] = round(df_novos["Qtd"] * df_novos["Valor_Unitario"], 2)
                    
                    df_novos["Unidade"] = "Unid/Kg"
                    df_novos["Contrato"] = tipo_contrato_upload
                    df_novos["Status_Orgao"] = "PENDENTE"
                    df_novos["Status_Repasse"] = "AGUARDANDO ÓRGÃO"
                    
                    df_novos = df_novos[~df_novos["Produtor"].isin(["NAN", "NONE", ""])]
                    
                    for p in df_novos["Produtor"].unique():
                        if p not in st.session_state.lista_produtores:
                            st.session_state.lista_produtores.append(p)
                            
                    st.session_state.base_romaneios = pd.concat([st.session_state.base_romaneios, df_novos], ignore_index=True)
                    salvar_dados_nuvem()
                    st.success(f"🎉 **{len(df_novos)}** lançamentos importados com sucesso!")
                    st.rerun()

            # PREFEITURA
            elif tipo_contrato_upload == "PREFEITURA":
                df_raw = pd.read_excel(excel_file, sheet_name=aba_alvo, header=None)
                mes_detectado = "JULHO/2026"
                for r in range(0, min(5, len(df_raw))):
                    for c in range(0, len(df_raw.columns)):
                        val = str(df_raw.iloc[r, c]).strip().upper()
                        if val in ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]:
                            mes_detectado = f"{val}/2026"
                            break
                
                idx_header = None
                for idx, row in df_raw.iterrows():
                    if any("PRODUTO" in str(x).upper() for x in row.values):
                        idx_header = idx
                        break
                
                if idx_header is not None:
                    df_matriz = pd.read_excel(excel_file, sheet_name=aba_alvo, skiprows=idx_header)
                    if st.button("⚡ Processar e Importar PREFEITURA"):
                        cols = list(df_matriz.columns)
                        col_produto = cols[0]
                        col_preco = next((c for c in cols if "VALOR" in str(c).upper() or "UN" in str(c).upper()), cols[2])
                        idx_preco = cols.index(col_preco)
                        cols_produtores = [c for c in cols[idx_preco+1:] if not any(x in str(c).upper() for x in ["TOTAL", "SOMA"])]
                        
                        registros = []
                        for _, row in df_matriz.iterrows():
                            nome_prod = str(row[col_produto]).strip().title()
                            if nome_prod == "Nan" or "VALOR TOTAL" in nome_prod.upper(): continue
                            
                            p_unit = converter_para_float(pd.Series([row[col_preco]])).iloc[0]
                            
                            for p_col in cols_produtores:
                                q_num = converter_para_float(pd.Series([row[p_col]])).iloc[0]
                                if q_num > 0:
                                    v_tot = round(q_num * p_unit, 2)
                                    registros.append({
                                        "Mês": mes_detectado, "Data": str(date.today()), "Contrato": "PREFEITURA",
                                        "Romaneio": "PREF-" + mes_detectado.split("/")[0], "Produtor": str(p_col).strip().upper(),
                                        "Estabelecimento": "PREFEITURA MUNICIPAL", "Produto": nome_prod,
                                        "Qtd": q_num, "Unidade": "Unid/Kg", "Valor_Unitario": p_unit, "Valor_Total": v_tot,
                                        "Status_Orgao": "PENDENTE", "Status_Repasse": "AGUARDANDO ÓRGÃO"
                                    })
                        
                        df_pref = pd.DataFrame(registros)
                        if not df_pref.empty:
                            for p in df_pref["Produtor"].unique():
                                if p not in st.session_state.lista_produtores: st.session_state.lista_produtores.append(p)
                            st.session_state.base_romaneios = pd.concat([st.session_state.base_romaneios, df_pref], ignore_index=True)
                            salvar_dados_nuvem()
                            st.success(f"🎉 **{len(df_pref)}** itens da Prefeitura importados!")
                            st.rerun()
        except Exception as err:
            st.error(f"Erro ao processar: {err}")

# =============================================================================
# ABA 3: ESPELHO DE NF
# =============================================================================
with tab_espelho_nf:
    st.subheader("📄 Espelho para Emissão de NFPe")
    c1, c2, c3 = st.columns(3)
    p_nf = c1.selectbox("1. Produtor", sorted(st.session_state.lista_produtores), key="esp_p")
    m_nf = c2.selectbox("2. Período", ["JULHO/2026", "AGOSTO/2026", "SETEMBRO/2026"], key="esp_m")
    c_nf = c3.selectbox("3. Contrato", ["CONAB", "PNAE / FUNDEPAR", "PREFEITURA", "SEAB"], key="esp_c")
    
    st.divider()
    if not st.session_state.base_romaneios.dropna(how="all").empty:
        df_nf = st.session_state.base_romaneios[
            (st.session_state.base_romaneios["Produtor"] == p_nf) &
            (st.session_state.base_romaneios["Mês"] == m_nf) &
            (st.session_state.base_romaneios["Contrato"] == c_nf)
        ]
        if not df_nf.empty:
            tab_itens = df_nf.groupby(["Produto", "Unidade", "Valor_Unitario"]).agg(Qtd_Total=("Qtd", "sum"), Valor_Bruto_Item=("Valor_Total", "sum")).reset_index()
            st.dataframe(tab_itens, use_container_width=True, hide_index=True)
            v_bruto = round(float(tab_itens["Valor_Bruto_Item"].sum()), 2)
            v_desc = round(v_bruto * (st.session_state.taxa_adm_pct / 100.0), 2)
            m1, m2, m3 = st.columns(3)
            m1.metric("Valor Bruto", f"R$ {v_bruto:,.2f}")
            m2.metric(f"Dedução Adm. ({st.session_state.taxa_adm_pct:.1f}%)", f"- R$ {v_desc:,.2f}")
            m3.metric("🟢 Valor Líquido", f"R$ {v_bruto - v_desc:,.2f}")
        else: st.info("Nenhuma entrega encontrada para esses filtros.")
    else: st.info("Nenhum dado cadastrado.")

# =============================================================================
# ABA 4: CONTROLE FINANCEIRO
# =============================================================================
with tab_financeiro:
    st.subheader("🏛️ Controle de Pagamentos")
    df_fin = st.session_state.base_romaneios.copy()
    if contrato_global != "TODOS" and not df_fin.dropna(how="all").empty:
        df_fin = df_fin[df_fin["Contrato"] == contrato_global]
    if not df_fin.dropna(how="all").empty:
        cols_m = [c for c in ["Mês", "Contrato", "Romaneio", "Produtor", "Valor_Total", "Status_Orgao", "Status_Repasse"] if c in df_fin.columns]
        st.dataframe(df_fin[cols_m], use_container_width=True, hide_index=True)
    else: st.info("Nenhum romaneio registrado.")

# =============================================================================
# ABA 5: DASHBOARDS
# =============================================================================
with tab_relatorios:
    st.subheader("📊 Indicadores Gerenciais")
    df_dash = st.session_state.base_romaneios.copy()
    if contrato_global != "TODOS" and not df_dash.dropna(how="all").empty:
        df_dash = df_dash[df_dash["Contrato"] == contrato_global]
    if not df_dash.dropna(how="all").empty:
        k1, k2, k3, k4 = st.columns(4)
        v_fat = round(float(df_dash['Valor_Total'].sum()), 2)
        v_vol = round(float(df_dash['Qtd'].sum()), 2)
        k1.metric("Faturamento Bruto", f"R$ {v_fat:,.2f}")
        k2.metric("Volume Entregue", f"{v_vol:,.2f}")
        k3.metric("Romaneios", len(df_dash["Romaneio"].dropna().unique()))
        k4.metric("Produtores Ativos", len(df_dash["Produtor"].dropna().unique()))
    else: st.info("Nenhum dado acumulado.")

# =============================================================================
# ABA 6: CADASTROS
# =============================================================================
with tab_cadastros:
    st.subheader("⚙️ Central de Cadastros")
    sc1, sc2, sc3 = st.tabs(["👨‍🌾 Produtores", "📦 Produtos & Preços", "⚙️ Parâmetros"])
    with sc1:
        with st.form("form_p", clear_on_submit=True):
            n_p = st.text_input("Nome do Produtor")
            if st.form_submit_button("💾 Cadastrar"):
                if n_p.strip() != "":
                    st.session_state.lista_produtores.append(n_p.strip().upper())
                    salvar_dados_nuvem()
                    st.success("Produtor salvo!")
                    st.rerun()
        st.dataframe(pd.DataFrame({"Produtores": sorted(st.session_state.lista_produtores)}), use_container_width=True)
    with sc2:
        with st.form("form_prod", clear_on_submit=True):
            c_a = st.selectbox("Contrato", ["CONAB", "PNAE / FUNDEPAR", "PREFEITURA", "SEAB"])
            p_n = st.text_input("Produto")
            p_u = st.selectbox("Unidade", ["Kg", "Maço", "Caixa 20kg", "Dúzia", "Unidade"])
            p_v = st.number_input("Preço Unitário", min_value=0.01, value=5.00)
            if st.form_submit_button("💾 Salvar Produto"):
                if p_n.strip() != "":
                    st.session_state.tabela_precos = pd.concat([st.session_state.tabela_precos, pd.DataFrame([{"Contrato": c_a, "Produto": p_n.strip().title(), "Unidade": p_u, "Preco_Unitario": round(float(p_v), 2)}])], ignore_index=True)
                    salvar_dados_nuvem()
                    st.success("Produto salvo!")
                    st.rerun()
        st.dataframe(st.session_state.tabela_precos, use_container_width=True, hide_index=True)
    with sc3:
        with st.form("form_tx"):
            n_tx = st.number_input("Taxa Adm (%)", min_value=0.0, max_value=50.0, value=float(st.session_state.taxa_adm_pct))
            if st.form_submit_button("💾 Atualizar Taxa"):
                st.session_state.taxa_adm_pct = n_tx
                salvar_dados_nuvem()
                st.success("Taxa atualizada!")
                st.rerun()
