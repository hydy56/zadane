import os
from sqlmodel import SQLModel, create_engine, Session

# Odczytaj zmienne bezpośrednio z environment Dockera
DATABASE_URL = os.getenv("DATABASE_URL")
OLLAMA_URL = os.getenv("OLLAMA_URL")

# Debug - sprawdź czy zmienne są ustawione
print("=== Environment Variables ===")
print(f"DATABASE_URL: {DATABASE_URL}")
print(f"OLLAMA_URL: {OLLAMA_URL}")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is not set!")

print(f"✅ Using DATABASE_URL: {DATABASE_URL}")

try:
    engine = create_engine(DATABASE_URL, echo=True)
    print("✅ Database engine created successfully")
except Exception as e:
    print(f"❌ Error creating database engine: {e}")
    raise

def init_db():
    try:
        SQLModel.metadata.create_all(engine)
        print("✅ Database tables created successfully")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise

def get_session():
    with Session(engine) as session:
        yield session