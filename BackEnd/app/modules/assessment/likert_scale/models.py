from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

# Se a sua base base_class estiver no shared/db:
from app.shared.db import Base 


# Escala Likert 
class LikertScale(Base):
    __tablename__ = "likert_scales"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False) # Ex: "Escala 5 Pontos (Concordância)", "eNPS (0-10)"
    min_score = Column(Integer, default=1, nullable=False) # Ex: 1
    max_score = Column(Integer, default=5, nullable=False) # Ex: 5
    min_label = Column(String, default="Discordo Totalmente", nullable=False)
    max_label = Column(String, default="Concordo Totalmente", nullable=False)
    
    is_active = Column(Boolean, default=True)

    # AUDITORIA
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    created_by_id = Column(String, ForeignKey("employees.id"), nullable=False)
    updated_by_id = Column(String, ForeignKey("employees.id"), nullable=True)

    # Relacionamentos de Auditoria
    created_by = relationship("Employee", foreign_keys=[created_by_id])
    updated_by = relationship("Employee", foreign_keys=[updated_by_id])
    
    questions = relationship("Question", back_populates="likert_scale")



class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(Text, nullable=False) # Ex: "Sinto que meu trabalho é valorizado pelo meu gestor."
    description = Column(Text, nullable=True) # Explicação adicional para quem vai responder
    category = Column(String, nullable=True) # Ex: "Liderança", "Reconhecimento", "Bem-estar"
    is_active = Column(Boolean, default=True)
    is_required = Column(Boolean, default=True, nullable=False)

    # Vínculo com a Escala Likert
    likert_scale_id = Column(String, ForeignKey("likert_scales.id"), nullable=False)
    likert_scale = relationship("LikertScale", back_populates="questions")

    # Caso a pergunta tenha opções fixas customizadas pré-geradas
    options = relationship("LikertOption", back_populates="question", cascade="all, delete-orphan")

    # AUDITORIA
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    created_by_id = Column(String, ForeignKey("employees.id"), nullable=False)
    updated_by_id = Column(String, ForeignKey("employees.id"), nullable=True)

    created_by = relationship("Employee", foreign_keys=[created_by_id])
    updated_by = relationship("Employee", foreign_keys=[updated_by_id])


class LikertOption(Base):
    __tablename__ = "likert_options"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    
    score_value = Column(Integer, nullable=False) # Ex: 1, 2, 3, 4, 5
    label = Column(String, nullable=False) # Ex: "1 - Discordo Totalmente", "3 - Neutro", etc.
    
    question = relationship("Question", back_populates="options")