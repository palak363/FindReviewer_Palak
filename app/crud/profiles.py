# app/crud/profiles.py

from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Tuple, Optional
import json

from .. import models


def get_author_by_id(db: Session, author_id: int):
    """Get author by ID"""
    return db.query(models.Author).filter(models.Author.author_id == author_id).first()


def get_author_papers(db: Session, author_id: int, limit: int = 100):
    """Get all papers for a specific author"""
    return (
        db.query(models.Paper)
        .join(models.PaperAuthor, models.Paper.paper_id == models.PaperAuthor.paper_id)
        .filter(models.PaperAuthor.author_id == author_id)
        .order_by(models.Paper.year.desc())
        .limit(limit)
        .all()
    )


def get_author_domains(db: Session, author_id: int) -> List[Tuple[str, int]]:
    """Get all domains an author has published in with paper counts"""
    domain_counts = (
        db.query(
            models.Domain.name, 
            func.count(models.PaperDomain.paper_id).label("count")
        )
        .join(
            models.PaperDomain, 
            models.Domain.domain_id == models.PaperDomain.domain_id
        )
        .join(
            models.Paper,
            models.PaperDomain.paper_id == models.Paper.paper_id
        )
        .join(
            models.PaperAuthor,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        )
        .filter(models.PaperAuthor.author_id == author_id)
        .group_by(models.Domain.name)
        .all()
    )
    return domain_counts


def get_author_research_methods(db: Session, author_id: int) -> List[Tuple[str, int]]:
    """Get all research methods an author has used with paper counts"""
    method_counts = (
        db.query(
            models.ResearchMethod.name, 
            func.count(models.PaperResearchMethod.paper_id).label("count")
        )
        .join(
            models.PaperResearchMethod, 
            models.ResearchMethod.method_id == models.PaperResearchMethod.method_id
        )
        .join(
            models.Paper,
            models.PaperResearchMethod.paper_id == models.Paper.paper_id
        )
        .join(
            models.PaperAuthor,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        )
        .filter(models.PaperAuthor.author_id == author_id)
        .group_by(models.ResearchMethod.name)
        .all()
    )
    return method_counts


def assign_paper_domain(db: Session, paper_id: int, domain_name: str) -> bool:
    """Assign a domain to a paper"""
    # Check if domain exists, create if not
    domain = db.query(models.Domain).filter(models.Domain.name == domain_name).first()
    if not domain:
        domain = models.Domain(name=domain_name)
        db.add(domain)
        db.flush()  # Get the domain_id
    
    # Check if mapping already exists
    existing = (
        db.query(models.PaperDomain)
        .filter(
            models.PaperDomain.paper_id == paper_id,
            models.PaperDomain.domain_id == domain.domain_id
        )
        .first()
    )
    
    if not existing:
        paper_domain = models.PaperDomain(
            paper_id=paper_id,
            domain_id=domain.domain_id
        )
        db.add(paper_domain)
        db.commit()
        return True
    return False


def assign_paper_research_method(db: Session, paper_id: int, method_name: str) -> bool:
    """Assign a research method to a paper"""
    # Check if method exists, create if not
    method = db.query(models.ResearchMethod).filter(models.ResearchMethod.name == method_name).first()
    if not method:
        method = models.ResearchMethod(name=method_name)
        db.add(method)
        db.flush()  # Get the method_id
    
    # Check if mapping already exists
    existing = (
        db.query(models.PaperResearchMethod)
        .filter(
            models.PaperResearchMethod.paper_id == paper_id,
            models.PaperResearchMethod.method_id == method.method_id
        )
        .first()
    )
    
    if not existing:
        paper_method = models.PaperResearchMethod(
            paper_id=paper_id,
            method_id=method.method_id
        )
        db.add(paper_method)
        db.commit()
        return True
    return False


def determine_expertise_level(publication_count: int) -> str:
    """Determine expertise level based on publication count"""
    if publication_count >= 10:
        return "Expert"
    elif publication_count >= 7:
        return "Intermediate"
    elif publication_count >= 3:
        return "Novice"
    else:
        return "None"
