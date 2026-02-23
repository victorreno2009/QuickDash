import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import os

API_BASE = "http://localhost:8000"

# Estado
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("Protótipo - Login / Cadastro")
    st.info("Use qualquer email + senha (é protótipo local, sem segurança real)")
    
    col1, col2 = st.columns(2)
    with col1:
        email = st.text_input("Email")
    with col2:
        senha = st.text_input("Senha", type="password")
    
    if st.button("Entrar / Criar conta"):
        if email and senha:
            try:
                resp = requests.post(f"{API_BASE}/login", json={"email": email.strip(), "senha": senha.strip()})
                resp.raise_for_status()
                st.session_state.user = resp.json()
                st.success(f"Bem-vindo, {email}!")
                st.rerun()
            except Exception as e:
                st.error(f"Erro: {e}")
        else:
            st.warning("Preencha os campos")
else:
    st.title(f"Olá, {st.session_state.user['email']}")
    
    st.header("Upload de Planilha")
    uploaded = st.file_uploader("Selecione o Excel", type=["xlsx", "xls"])
    
    if uploaded and st.button("Processar e Gerar Relatório"):
        with st.spinner("Enviando e processando..."):
            files = {"file": (uploaded.name, uploaded.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
            resp = requests.post(
                f"{API_BASE}/upload/{st.session_state.user['user_id']}",
                files=files
            )
            if resp.status_code == 200:
                result = resp.json()
                st.success(result["mensagem"])
                
                pdf_path = result["pdf_filename"]
                full_pdf_path = os.path.join(os.path.dirname(__file__), "..", pdf_path)
                
                if os.path.exists(full_pdf_path):
                    with open(full_pdf_path, "rb") as f:
                        st.download_button(
                            "Baixar PDF Gerado",
                            f,
                            file_name=pdf_path,
                            mime="application/pdf"
                        )
                else:
                    st.warning("PDF gerado, mas não encontrado no caminho esperado.")
            else:
                try:
                    st.error(resp.json().get("detail", "Erro desconhecido"))
                except:
                    st.error("Erro na comunicação com o backend")
    
    if st.button("Sair"):
        st.session_state.user = None
        st.rerun()