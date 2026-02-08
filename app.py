import streamlit as st
import pandas as pd
from fpdf import FPDF
from datetime import date
import os

# Configuração da Página
st.set_page_config(page_title="MyOvertime Minimal", page_icon="⏱️", layout="wide")

DB_FILE = "historico_horas.csv"
CONFIG_FILE = "configuracoes.csv"

# --- FUNÇÕES DE DADOS ---
def carregar_config():
    if os.path.exists(CONFIG_FILE):
        return pd.read_csv(CONFIG_FILE).iloc[0].to_dict()
    return {"salario": 820.0, "horas_mensais": 176}

def salvar_config(salario, horas):
    df = pd.DataFrame([{"salario": salario, "horas_mensais": horas}])
    df.to_csv(CONFIG_FILE, index=False)

def carregar_dados():
    if os.path.exists(DB_FILE):
        return pd.read_csv(DB_FILE)
    return pd.DataFrame(columns=["Data", "H_50", "H_75", "H_100", "Total_Euro"])

conf = carregar_config()
df_hist = carregar_dados()

# --- SIDEBAR ---
with st.sidebar:
    st.title("⚙️ Definições")
    novo_salario = st.number_input("Ordenado Base (€)", value=float(conf['salario']), step=10.0)
    novas_horas = st.number_input("Horas Contratuais", value=int(conf['horas_mensais']))
    
    if st.button("💾 Guardar Salário"):
        salvar_config(novo_salario, novas_horas)
        st.success("Salvo!")
        st.rerun()
    
    v_hora_base = novo_salario / novas_horas

# --- DASHBOARD PRINCIPAL ---
st.title("⏱️ MyOvertime")

# Cards de Resumo
tot_50 = df_hist["H_50"].sum() if not df_hist.empty else 0
tot_75 = df_hist["H_75"].sum() if not df_hist.empty else 0
tot_100 = df_hist["H_100"].sum() if not df_hist.empty else 0
dinheiro_total = df_hist["Total_Euro"].sum() if not df_hist.empty else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Horas 50%", f"{tot_50}h")
c2.metric("Horas 75%", f"{tot_75}h")
c3.metric("Horas 100%", f"{tot_100}h")
c4.metric("💰 TOTAL", f"{dinheiro_total:.2f} €")

# --- ABAS ---
tab_registo, tab_historico, tab_pdf = st.tabs(["➕ Registar", "📅 Ver Dias", "📄 Exportar"])

with tab_registo:
    # O clear_on_submit garante que os campos voltam a zero
    with st.form("form_limpo", clear_on_submit=True):
        data_reg = st.date_input("Data", date.today())
        
        col1, col2, col3 = st.columns(3)
        # Usando number_input que tem os botões + e -
        with col1:
            h50 = st.number_input("Horas a 50%", min_value=0, max_value=24, step=1)
        with col2:
            h75 = st.number_input("Horas a 75%", min_value=0, max_value=24, step=1)
        with col3:
            h100 = st.number_input("Horas a 100%", min_value=0, max_value=24, step=1)
        
        if st.form_submit_button("✅ Guardar e Limpar"):
            if h50 == 0 and h75 == 0 and h100 == 0:
                st.error("Insira pelo menos 1 hora.")
            else:
                valor = (h50 * v_hora_base * 1.5) + (h75 * v_hora_base * 1.75) + (h100 * v_hora_base * 2.0)
                novo_dado = pd.DataFrame([{
                    "Data": data_reg.strftime("%d/%m/%Y"),
                    "H_50": int(h50), "H_75": int(h75), "H_100": int(h100), 
                    "Total_Euro": round(valor, 2)
                }])
                df_hist = pd.concat([df_hist, novo_dado], ignore_index=True)
                df_hist.to_csv(DB_FILE, index=False)
                st.rerun()

with tab_historico:
    if not df_hist.empty:
        if st.button("🗑️ Apagar Última Entrada"):
            df_hist = df_hist.drop(df_hist.index[-1])
            df_hist.to_csv(DB_FILE, index=False)
            st.rerun()
        st.table(df_hist) # st.table é mais simples e estática que st.dataframe
    else:
        st.info("Sem registos.")

with tab_pdf:
    if not df_hist.empty:
        if st.button("Gerar PDF"):
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 14)
            pdf.cell(190, 10, "Relatorio de Horas Extra", ln=True, align="C")
            pdf.ln(10)
            pdf.set_font("Arial", "", 10)
            for _, r in df_hist.iterrows():
                linha = f"Data: {r['Data']} | 50%:{r['H_50']}h | 75%:{r['H_75']}h | 100%:{r['H_100']}h | Total: {r['Total_Euro']}€"
                pdf.cell(0, 10, linha, 1, 1)
            pdf.output("relatorio.pdf")
            with open("relatorio.pdf", "rb") as f:
                st.download_button("Baixar Relatório", f, file_name="Horas.pdf")