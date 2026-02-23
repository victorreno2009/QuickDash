from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
import shutil
import os
from datetime import datetime
from database import get_db, init_db
from utils import processar_excel, gerar_pdf


app = FastAPI(title="Protótipo Relatórios API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501", "*"],  # * para debug
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/login")
def login(data: dict, db: Session = Depends(get_db)):
    email = data.get("email")
    senha = data.get("senha")
    if not email or not senha:
        raise HTTPException(400, "Email e senha são obrigatórios")
    
    result = db.execute(
        text("SELECT id FROM usuarios WHERE email = :email AND senha = :senha"),
        {"email": email.strip(), "senha": senha.strip()}
    ).fetchone()
    
    if result:
        return {"user_id": result[0], "email": email}
    
    # Cria novo usuário (protótipo – sem hash de senha)
    db.execute(
        text("INSERT INTO usuarios (email, senha) VALUES (:email, :senha)"),
        {"email": email.strip(), "senha": senha.strip()}
    )
    db.commit()
    
    new_id = db.execute(text("SELECT last_insert_rowid()")).scalar()
    return {"user_id": new_id, "email": email}

@app.post("/upload/{user_id}")
async def upload_excel(user_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(400, "Apenas arquivos .xlsx ou .xls são permitidos")
    
    temp_path = os.path.join(os.path.dirname(__file__), f"temp_{file.filename}")
    pdf_filename = f"relatorio_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    pdf_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), pdf_filename)
    
    try:
        # Salva arquivo temporário
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Processa
        dados_json, df = processar_excel(temp_path)
        
        # Salva no banco
        timestamp = datetime.now().isoformat()
        db.execute(
            text("""
                INSERT INTO processamentos (user_id, timestamp, nome_arquivo, dados_json)
                VALUES (:user_id, :timestamp, :nome_arquivo, :dados_json)
            """),
            {
                "user_id": user_id,
                "timestamp": timestamp,
                "nome_arquivo": file.filename,
                "dados_json": dados_json
            }
        )
        db.commit()
        
        # Gera PDF
        gerar_pdf(df, pdf_path)
        
        return {
            "status": "success",
            "pdf_filename": pdf_filename,
            "mensagem": "Arquivo processado e PDF gerado com sucesso"
        }
    
    except ValueError as ve:
        raise HTTPException(400, str(ve))
    except Exception as e:
        raise HTTPException(500, f"Erro interno no processamento: {str(e)}")
    
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except:
                pass