import streamlit as st
import pandas as pd
import os
from google import genai
from google.genai.errors import APIError

# --- CONFIGURAÇÃO DA CHAVE DE API ---
# A chave será lida da variável secreta 'GEMINI_API_KEY' que configuraremos no Streamlit Cloud
API_KEY = os.getenv("GEMINI_API_KEY")

# --- PROMPT DE SISTEMA (O CÉREBRO DA IA) ---
# ** SUBSTITUA A LINHA ABAIXO PELO SEU PROMPT DE SISTEMA REAL **
SYSTEM_PROMPT = """Criar um aplicativo mobile de controle financeiro pessoal, com dashboard interativo, gestão de receitas e despesas, categorias editáveis, fluxo de caixa, saldo real e saldo previsto até datas futuras.\n\nO aplicativo deve ser mobile-first, intuitivo, rápido de usar no dia a dia e baseado em regras financeiras claras, replicando e superando uma planilha financeira avançada."""

# --- INICIALIZAÇÃO E MODELO ---
try:
    if API_KEY:
        client = genai.Client(api_key=API_KEY)
        model = 'gemini-2.5-flash'
    else:
        st.warning("GEMINI_API_KEY não configurada. A funcionalidade de Análise de IA não funcionará.")
        client = None
except Exception as e:
    st.error(f"Erro ao inicializar o cliente Gemini: {e}")
    client = None

# --- CONFIGURAÇÃO INICIAL DO APP ---
st.set_page_config(layout="centered", page_title="Controle Financeiro Pessoal")
st.title("💰 Meu Controle Financeiro AI")

# Inicializa o estado de sessão (onde as transações são salvas temporariamente)
if 'transacoes' not in st.session_state:
    st.session_state.transacoes = []

# --- FORMULÁRIO DE ENTRADA ---
with st.form("transacao_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.01, format="%.2f")
    with col2:
        tipo = st.selectbox("Tipo", ["Gasto", "Receita"])
    
    categoria = st.selectbox("Categoria", [
        "Alimentação", "Moradia", "Transporte", "Lazer", "Salário", "Outros"
    ])
    
    descricao = st.text_input("Descrição (Opcional)")
    
    submit_button = st.form_submit_button("Adicionar Transação")

    if submit_button:
        if valor > 0:
            st.session_state.transacoes.append({
                "Data": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                "Tipo": tipo,
                "Categoria": categoria,
                "Valor": valor if tipo == "Receita" else -valor,
                "Descricao": descricao
            })
            st.success("Transação adicionada com sucesso!")
        else:
            st.error("O valor deve ser maior que zero.")

# --- CÁLCULO E VISUALIZAÇÃO ---

# 1. Saldo Total
saldo_total = sum(item["Valor"] for item in st.session_state.transacoes)

if saldo_total >= 0:
    st.success(f"Saldo Atual: R$ {saldo_total:,.2f}")
else:
    st.error(f"Saldo Atual: R$ {saldo_total:,.2f}")

# 2. Tabela de Transações
if st.session_state.transacoes:
    st.subheader("Histórico de Transações")
    df = pd.DataFrame(st.session_state.transacoes)
    
    # Formata a coluna Valor para mostrar como moeda
    df['Valor (R$)'] = df['Valor'].apply(lambda x: f"R$ {x:,.2f}")
    
    st.dataframe(df.drop(columns=['Valor']), use_container_width=True, hide_index=True)

# 3. ANÁLISE DE IA (INTEGRAÇÃO GEMINI)
if st.button("Pedir Análise Financeira (AI)"):
    if client and st.session_state.transacoes:
        with st.spinner("Analisando dados com Gemini..."):
            # Cria a string de dados para enviar ao Gemini
            dados_para_ia = df.to_markdown(index=False)
            
            # Constrói o Prompt final
            prompt_final = (
                "Aqui estão as transações financeiras para análise:\n\n"
                f"{dados_para_ia}\n\n"
                f"O saldo atual é R$ {saldo_total:,.2f}. Por favor, aplique as instruções de sistema e forneça a análise."
            )
            
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt_final,
                    config=dict(system_instruction=SYSTEM_PROMPT)
                )
                st.subheader("🤖 Análise do Gemini")
                st.markdown(response.text)
            except APIError as e:
                st.error(f"Erro na API do Gemini. Verifique sua chave e cota. Erro: {e}")
            except Exception as e:
                st.error(f"Ocorreu um erro inesperado: {e}")
    elif not st.session_state.transacoes:
        st.warning("Adicione transações antes de pedir uma análise.")
    elif not client:
        st.warning("O cliente Gemini não foi inicializado (Verifique a API Key).")