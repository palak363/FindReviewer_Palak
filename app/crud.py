# app/crud.py

from sqlalchemy.orm import Session
from . import models, schemas
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas

# PAPERS
def create_paper(db: Session, paper: schemas.PaperCreate):
    db_paper = models.Paper(**paper.dict())
    db.add(db_paper)
    db.commit()
    db.refresh(db_paper)
    return db_paper

def get_paper(db: Session, paper_id: int):
    return db.query(models.Paper).filter(models.Paper.paper_id == paper_id).first()

def get_papers(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Paper).offset(skip).limit(limit).all()

# AUTHORS
def create_author(db: Session, author: schemas.AuthorCreate):
    db_author = models.Author(**author.dict())
    db.add(db_author)
    db.commit()
    db.refresh(db_author)
    return db_author

def get_author(db: Session, author_id: int):
    return db.query(models.Author).filter(models.Author.author_id == author_id).first()

def get_authors(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Author).offset(skip).limit(limit).all()

def search_authors(db: Session, keyword: str, min_publications: int = 1, top_n: int = 10):
    # Base query joining the necessary tables once
    base_query = db.query(
        models.Author.author_id,
        models.Author.name,
        func.count(models.Paper.paper_id).label('publication_count')
    )

    # Join the tables only once with proper conditions
    if keyword:
        base_query = base_query.join(
            models.PaperAuthor,
            models.Author.author_id == models.PaperAuthor.author_id
        ).join(
            models.Paper,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        ).filter(
            models.Paper.title.ilike(f"%{keyword}%")
        )
    else:
        base_query = base_query.join(
            models.PaperAuthor,
            models.Author.author_id == models.PaperAuthor.author_id
        ).join(
            models.Paper,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        )

    # Group by and apply conditions
    authors_with_counts = base_query.group_by(
        models.Author.author_id,
        models.Author.name
    ).having(
        func.count(models.Paper.paper_id) >= min_publications
    ).order_by(
        func.count(models.Paper.paper_id).desc()
    ).limit(top_n).all()

    results = []
    for author_id, name, count in authors_with_counts:
        # Get relevant papers for this author
        papers_query = db.query(models.Paper).join(
            models.PaperAuthor,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        ).filter(
            models.PaperAuthor.author_id == author_id
        )
        
        if keyword:
            papers_query = papers_query.filter(
                models.Paper.title.ilike(f"%{keyword}%")
            )

        papers = papers_query.all()

        author_data = {
            "author_id": author_id,
            "name": name,
            "publication_count": count,
            "papers": [
                {
                    "title": paper.title,
                    "year": paper.year,
                    "doi": paper.doi,
                    "url": paper.url
                }
                for paper in papers
            ]
        }
        results.append(author_data)

    return results