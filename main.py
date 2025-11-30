from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI(title="Sistema Acadêmico - Alunos")

# Banco de dados SQLite (arquivo alunos.db na pasta do projeto)
engine = create_engine("sqlite:///alunos.db", connect_args={"check_same_thread": False})
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# Modelo ORM
class Aluno(Base):
    __tablename__ = "alunos"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    curso = Column(String, nullable=False)
    matricula = Column(String, nullable=False, unique=True)

Base.metadata.create_all(bind=engine)

# Schemas Pydantic
class AlunoInput(BaseModel):
    nome: str
    curso: str
    matricula: str

class AlunoOutput(AlunoInput):
    id: int

    class Config:
        orm_mode = True

# Dependência simples para sessão
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def home():
    return {"mensagem": "Sistema Acadêmico - Sistemas de Informação (FastAPI + SQLite)"}

# CREATE
@app.post("/alunos", response_model=AlunoOutput)
def cadastrar_aluno(aluno: AlunoInput):
    db = next(get_db())
    # checar matrícula única
    exists = db.query(Aluno).filter(Aluno.matricula == aluno.matricula).first()
    if exists:
        raise HTTPException(status_code=400, detail="Matrícula já cadastrada")
    novo = Aluno(nome=aluno.nome, curso=aluno.curso, matricula=aluno.matricula)
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return novo

# READ (listar todos)
@app.get("/alunos", response_model=list[AlunoOutput])
def listar_alunos():
    db = next(get_db())
    return db.query(Aluno).all()

# READ (pegar por id)
@app.get("/alunos/{id}", response_model=AlunoOutput)
def obter_aluno(id: int):
    db = next(get_db())
    aluno = db.query(Aluno).filter(Aluno.id == id).first()
    if aluno is None:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
    return aluno

# UPDATE
@app.put("/alunos/{id}", response_model=AlunoOutput)
def atualizar_aluno(id: int, aluno_input: AlunoInput):
    db = next(get_db())
    aluno = db.query(Aluno).filter(Aluno.id == id).first()
    if aluno is None:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
    # checar matrícula se mudou
    if aluno.matricula != aluno_input.matricula:
        exists = db.query(Aluno).filter(Aluno.matricula == aluno_input.matricula).first()
        if exists:
            raise HTTPException(status_code=400, detail="Matrícula já cadastrada para outro aluno")
    aluno.nome = aluno_input.nome
    aluno.curso = aluno_input.curso
    aluno.matricula = aluno_input.matricula
    db.commit()
    db.refresh(aluno)
    return aluno

# DELETE
@app.delete("/alunos/{id}")
def excluir_aluno(id: int):
    db = next(get_db())
    aluno = db.query(Aluno).filter(Aluno.id == id).first()
    if aluno is None:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
    db.delete(aluno)
    db.commit()
    return {"mensagem": "Aluno excluído com sucesso"}
