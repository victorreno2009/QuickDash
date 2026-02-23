import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from datetime import datetime
import os

def processar_excel(file_path: str):
    try:
        df = pd.read_excel(file_path, engine='openpyxl')
        print(f"Colunas originais do Excel: {df.columns.tolist()}")  # Debug no terminal do backend
        
        # Mapeamento automático expandido
        col_map = {}
        for col in df.columns:
            lower = str(col).lower().strip()
            if any(k in lower for k in ["data", "date", "dia", "dt", "gerado em"]):
                col_map[col] = "Data"
            elif any(k in lower for k in ["valor", "value", "total", "montante", "vlr", "preco", "nota", "pontos", "pt", "unidade"]):
                col_map[col] = "Valor"
            elif any(k in lower for k in ["desc", "descricao", "nome", "item", "observacao", "produto", "atividade", "matricula"]):
                col_map[col] = "Descricao"
        
        if not col_map:
            # Modo genérico se nada mapeado: assume primeira coluna como Descricao, e soma numéricas como Valor
            print("Nenhum mapeamento encontrado. Usando modo genérico.")
            if len(df.columns) > 0:
                col_map[df.columns[0]] = "Descricao"
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                df['Valor'] = df[numeric_cols].sum(axis=1)  # Soma colunas numéricas para um 'Valor' agregado
                print("Criado 'Valor' agregado a partir de colunas numéricas.")
        
        df = df.rename(columns=col_map)
        
        # Limpeza
        if "Data" in df.columns:
            df["Data"] = pd.to_datetime(df["Data"], errors="coerce")
        if "Valor" in df.columns:
            df["Valor"] = pd.to_numeric(df["Valor"], errors="coerce")
        
        df = df.dropna(how='all')  # Remove linhas completamente vazias
        
        print(f"Colunas após mapeamento: {df.columns.tolist()}")  # Mais debug
        return df.to_json(orient="records", date_format="iso"), df
    except Exception as e:
        raise ValueError(f"Erro ao processar Excel: {str(e)}")

def gerar_pdf(df: pd.DataFrame, output_path: str):
    try:
        c = canvas.Canvas(output_path, pagesize=letter)
        w, h = letter
        c.drawString(100, h - 80, "Relatório Gerado Automaticamente")
        c.drawString(100, h - 110, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        
        y = h - 150
        for _, row in df.iterrows():  # Remove limite head(50) para imprimir tudo
            data_str = str(row.get('Data', '—'))[:10] if pd.notna(row.get('Data')) else '—'
            desc_str = str(row.get('Descricao', '—'))[:50]
            valor_str = f"R$ {row.get('Valor', 0):.2f}" if pd.notna(row.get('Valor')) else "—"
            texto = f"{data_str} | {desc_str} | {valor_str}"
            c.drawString(80, y, texto)
            y -= 18
            if y < 60:
                c.showPage()
                y = h - 80
        c.save()
    except Exception as e:
        raise RuntimeError(f"Erro ao gerar PDF: {str(e)}")