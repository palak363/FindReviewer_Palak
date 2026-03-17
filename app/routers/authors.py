# app/routers/authors.py

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import func
import json
import numpy as np

from ..database import get_db
from .. import models, crud
from ..services.embedding_populator import get_embedding_for_text

router = APIRouter()

@router.get("/authors/search")
def search_authors(
    keyword: Optional[str] = None,
    min_publications: int = 1,
    top_n: int = 10,
    db: Session = Depends(get_db),
):
    """
    Title-based search:
    Filter authors by paper title substring.
    """
    results = crud.search_authors(db, keyword=keyword, min_publications=min_publications, top_n=top_n)
    return {"top_authors": results}


@router.get("/authors/semantic-search")
def semantic_search_authors(
    query: str,
    min_publications: int = 1,
    top_n: int = 10,
    start_year: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """
    Semantic search for authors based on paper embeddings.
    1) Embed the user's query in memory.
    2) Retrieve all embedded papers from DB (optionally filter by year).
    3) Calculate cosine similarity in Python (for small/medium datasets).
    4) Take top paper IDs and group them by author.
    5) Filter authors by min_publications, return top_n authors.
    """
    # 1) Get the embedding of the query
    query_embedding = get_embedding_for_text(query)

    # 2) Retrieve all papers that have embeddings
    papers_query = db.query(models.Paper).filter(models.Paper.embeddings.isnot(None))
    if start_year:
        papers_query = papers_query.filter(models.Paper.year >= start_year)

    all_papers = papers_query.all()
    if not all_papers:
        return {"top_authors": []}

    # 3) Compute cosine similarity in Python
    def cosine_similarity(vec1_json, vec2):
        # Parse JSON string to list if needed
        if isinstance(vec1_json, str):
            vec1 = np.array(json.loads(vec1_json))
        else:
            vec1 = np.array(vec1_json)
            
        v2 = np.array(vec2)
        
        # Ensure arrays are float type
        vec1 = vec1.astype(float)
        v2 = v2.astype(float)
        
        dot_product = np.dot(vec1, v2)
        norm_v1 = np.linalg.norm(vec1)
        norm_v2 = np.linalg.norm(v2)
        if norm_v1 == 0 or norm_v2 == 0:
            return 0.0
        return float(dot_product / (norm_v1 * norm_v2))

    paper_similarities = []
    for p in all_papers:
        try:
            sim = cosine_similarity(p.embeddings, query_embedding)
            paper_similarities.append((p.paper_id, sim))
        except Exception as e:
            print(f"Error processing paper {p.paper_id}: {e}")
            continue

    # Sort descending by similarity
    paper_similarities.sort(key=lambda x: x[1], reverse=True)

    # Restrict to some top slice (e.g. 200) to keep the group-by smaller
    top_paper_ids = [pid for (pid, sim) in paper_similarities[:200]]

    # If no relevant papers, return no authors
    if not top_paper_ids:
        return {"top_authors": []}

    # 4) Build a query to group these top papers by author
    base_query = (
        db.query(
            models.Author.author_id,
            models.Author.name,
            func.count(models.Paper.paper_id).label("publication_count")
        )
        .join(
            models.PaperAuthor,
            models.Author.author_id == models.PaperAuthor.author_id
        )
        .join(
            models.Paper,
            models.Paper.paper_id == models.PaperAuthor.paper_id
        )
        .filter(models.Paper.paper_id.in_(top_paper_ids))
    )

    # If we still want to filter by start_year in grouping
    if start_year:
        base_query = base_query.filter(models.Paper.year >= start_year)

    authors_with_counts = (
        base_query
        .group_by(models.Author.author_id, models.Author.name)
        .having(func.count(models.Paper.paper_id) >= min_publications)
        .order_by(func.count(models.Paper.paper_id).desc())
        .limit(top_n)
        .all()
    )

    # 5) For each author in the result, grab the relevant (top) papers
    results = []
    for author_id, name, count in authors_with_counts:
        papers_query = (
            db.query(models.Paper)
            .join(
                models.PaperAuthor,
                models.Paper.paper_id == models.PaperAuthor.paper_id
            )
            .filter(
                models.PaperAuthor.author_id == author_id,
                models.Paper.paper_id.in_(top_paper_ids)
            )
        )
        if start_year:
            papers_query = papers_query.filter(models.Paper.year >= start_year)

        author_papers = papers_query.all()
        paper_data = []
        for paper in author_papers:
            paper_data.append({
                "paper_id": paper.paper_id,
                "title": paper.title,
                "year": paper.year,
                "doi": paper.doi,
                "url": paper.url
            })

        results.append({
            "author_id": author_id,
            "name": name,
            "publication_count": count,
            "papers": paper_data
        })

    return {"top_authors": results}
