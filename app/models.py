# app/models.py

from sqlalchemy import JSON, Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Paper(Base):
    __tablename__ = "papers"

    paper_id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    year = Column(Integer, nullable=False)
    doi = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    abstract = Column(Text, nullable=True)
    embeddings = Column(JSON, nullable=True)

    authors = relationship("PaperAuthor", back_populates="paper")
    domains = relationship("PaperDomain", back_populates="paper")
    research_methods = relationship("PaperResearchMethod", back_populates="paper")


class Author(Base):
    __tablename__ = "authors"

    author_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)

    papers = relationship("PaperAuthor", back_populates="author")


class PaperAuthor(Base):
    __tablename__ = "paper_author"

    paper_id = Column(Integer, ForeignKey("papers.paper_id"), primary_key=True)
    author_id = Column(Integer, ForeignKey("authors.author_id"), primary_key=True)

    paper = relationship("Paper", back_populates="authors")
    author = relationship("Author", back_populates="papers")


class Domain(Base):
    __tablename__ = "domains"
    
    domain_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    
    papers = relationship("PaperDomain", back_populates="domain")


class ResearchMethod(Base):
    __tablename__ = "research_methods"
    
    method_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    
    papers = relationship("PaperResearchMethod", back_populates="method")


class PaperDomain(Base):
    __tablename__ = "paper_domain"
    
    paper_id = Column(Integer, ForeignKey("papers.paper_id"), primary_key=True)
    domain_id = Column(Integer, ForeignKey("domains.domain_id"), primary_key=True)
    
    paper = relationship("Paper", back_populates="domains")
    domain = relationship("Domain", back_populates="papers")


class PaperResearchMethod(Base):
    __tablename__ = "paper_research_method"
    
    paper_id = Column(Integer, ForeignKey("papers.paper_id"), primary_key=True)
    method_id = Column(Integer, ForeignKey("research_methods.method_id"), primary_key=True)
    
    paper = relationship("Paper", back_populates="research_methods")
    method = relationship("ResearchMethod", back_populates="papers")
