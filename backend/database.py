from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import os

# Caminho absoluto para evitar problemas com OneDrive/relativos
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "local_prototipo.db"))
print(f"Banco SQLite será criado em: {DB_PATH}")

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)  # mude para True se quiser ver SQL no terminal
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    print("Inicializando tabelas do banco...")
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS processamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                timestamp TEXT NOT NULL,
                nome_arquivo TEXT NOT NULL,
                dados_json TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES usuarios(id)
            )
        """))
        conn.commit()
    print("Tabelas criadas/inicializadas com sucesso.")

# Função geradora para injeção de dependência no FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Inicializa o banco na importação (roda uma vez ao iniciar o servidor)
init_db()