# app/routers/profiles.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, case, literal_column
from typing import Dict, List, Optional
import json

from ..database import get_db
from .. import models, crud

router = APIRouter()

# Expert level threshold constants
NOVICE_MIN = 3
NOVICE_MAX = 6
INTERMEDIATE_MIN = 7
INTERMEDIATE_MAX = 9
EXPERT_MIN = 10

@router.get("/authors/search-by-name")
def search_authors_by_name(
    name: str,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Search for authors by name.
    Returns a list of authors matching the provided name (partial match).
    """
    authors = (
        db.query(
            models.Author.author_id,
            models.Author.name,
            func.count(models.PaperAuthor.paper_id).label("publication_count")
        )
        .join(
            models.PaperAuthor, 
            models.Author.author_id == models.PaperAuthor.author_id,
            isouter=True
        )
        .filter(
            models.Author.name.ilike(f"%{name}%")
        )
        .group_by(models.Author.author_id, models.Author.name)
        .order_by(func.count(models.PaperAuthor.paper_id).desc())
        .limit(limit)
        .all()
    )
    
    results = []
    for author_id, name, publication_count in authors:
        results.append({
            "author_id": author_id,
            "name": name,
            "publication_count": publication_count
        })
        
    return {"authors": results}

@router.get("/authors/profile/{author_id}")
def get_author_profile(
    author_id: int,
    db: Session = Depends(get_db)
):
    """
    Get an author's full profile including:
    - Basic information
    - Publication history
    - Domain expertise levels
    - Research method expertise levels
    """
    # Get author basic info
    author = db.query(models.Author).filter(models.Author.author_id == author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    
    # Get all author's papers
    papers_query = (
        db.query(models.Paper)
        .join(models.PaperAuthor, models.Paper.paper_id == models.PaperAuthor.paper_id)
        .filter(models.PaperAuthor.author_id == author_id)
        .order_by(models.Paper.year.desc())
    )
    
    papers = papers_query.all()
    
    # Get domain expertise
    domain_expertise = calculate_author_domain_expertise(db, author_id)
    
    # Get research method expertise
    research_method_expertise = calculate_author_research_method_expertise(db, author_id)
    
    # Build response
    papers_data = []
    for paper in papers:
        papers_data.append({
            "paper_id": paper.paper_id,
            "title": paper.title,
            "year": paper.year,
            "doi": paper.doi,
            "url": paper.url
        })
    
    return {
        "author_id": author.author_id,
        "name": author.name,
        "publication_count": len(papers),
        "papers": papers_data,
        "domain_expertise": domain_expertise,
        "research_method_expertise": research_method_expertise
    }

def calculate_author_domain_expertise(db: Session, author_id: int) -> List[Dict]:
    """
    Calculate an author's expertise level in various domains based on their papers.
    Returns a list of dictionaries with domain name and expertise level.
    """
    # Get counts of papers in each domain for this author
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
    
    # Determine expertise levels
    expertise = []
    for domain_name, count in domain_counts:
        level = "None"
        if count >= EXPERT_MIN:
            level = "Expert"
        elif count >= INTERMEDIATE_MIN:
            level = "Intermediate"
        elif count >= NOVICE_MIN:
            level = "Novice"
            
        expertise.append({
            "domain": domain_name,
            "level": level,
            "paper_count": count
        })
    
    # Sort by expertise level: Expert > Intermediate > Novice
    expertise.sort(
        key=lambda x: (
            0 if x["level"] == "Expert" else 
            1 if x["level"] == "Intermediate" else 
            2 if x["level"] == "Novice" else 3,
            -x["paper_count"]  # Secondary sort by paper count (descending)
        )
    )
    
    return expertise

def calculate_author_research_method_expertise(db: Session, author_id: int) -> List[Dict]:
    """
    Calculate an author's expertise level in various research methods based on their papers.
    Returns a list of dictionaries with method name and expertise level.
    """
    # Get counts of papers using each research method for this author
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
    
    # Determine expertise levels
    expertise = []
    for method_name, count in method_counts:
        level = "None"
        if count >= EXPERT_MIN:
            level = "Expert"
        elif count >= INTERMEDIATE_MIN:
            level = "Intermediate"
        elif count >= NOVICE_MIN:
            level = "Novice"
            
        expertise.append({
            "method": method_name,
            "level": level,
            "paper_count": count
        })
    
    # Sort by expertise level: Expert > Intermediate > Novice
    expertise.sort(
        key=lambda x: (
            0 if x["level"] == "Expert" else 
            1 if x["level"] == "Intermediate" else 
            2 if x["level"] == "Novice" else 3,
            -x["paper_count"]  # Secondary sort by paper count (descending)
        )
    )
    
    return expertise
