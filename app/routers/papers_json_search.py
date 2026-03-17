# app/routers/papers_json_search.py

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import json
from sqlalchemy import func, case, literal, select, Float
from sqlalchemy.sql.expression import cast

from ..database import get_db
from .. import models
from ..services.embedding_populator import get_embedding_for_text

router = APIRouter()

class SearchCriteria(BaseModel):
    domains: Optional[List[str]] = []
    data_collection_methods: Optional[List[str]] = []
    data_analysis_methods: Optional[List[str]] = []

class PaperSimilarityResult(BaseModel):
    paper_id: int
    title: str
    year: Optional[int]
    doi: Optional[str]
    url: Optional[str]
    domains: List[str]
    research_methods: List[str]
    authors: List[Dict[str, Any]]
    similarity_score: float

@router.post("/papers/json-search", response_model=List[PaperSimilarityResult])
async def search_papers_with_json(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    limit: int = 10
):
    """
    Search for papers with similar domains and research methods based on a JSON file.
    The JSON file should contain domains, data_collection_methods, and data_analysis_methods.
    """
    # Read and parse the JSON file
    try:
        contents = await file.read()
        search_data = json.loads(contents)
        
        # Validate the format
        if not isinstance(search_data, dict):
            raise HTTPException(status_code=400, detail="Invalid JSON format. Expected an object.")
        
        # Create search criteria from JSON
        criteria = SearchCriteria(
            domains=search_data.get("domains", []),
            data_collection_methods=search_data.get("data_collection_methods", []),
            data_analysis_methods=search_data.get("data_analysis_methods", [])
        )
        
        if not (criteria.domains or criteria.data_collection_methods or criteria.data_analysis_methods):
            raise HTTPException(
                status_code=400, 
                detail="JSON must contain at least one of: domains, data_collection_methods, or data_analysis_methods"
            )
            
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON file")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    
    # Build the query for paper similarity based on domains and research methods
    # We'll calculate similarity score based on overlap of domains and methods
    
    # First, get all papers with their domains and methods
    papers_query = db.query(models.Paper).all()
    
    # Calculate similarity scores
    paper_scores = []
    for paper in papers_query:
        # Get domains for this paper
        domain_names = db.query(models.Domain.name).join(
            models.PaperDomain, 
            models.Domain.domain_id == models.PaperDomain.domain_id
        ).filter(
            models.PaperDomain.paper_id == paper.paper_id
        ).all()
        paper_domains = [d[0] for d in domain_names]
        
        # Get research methods for this paper
        method_names = db.query(models.ResearchMethod.name).join(
            models.PaperResearchMethod,
            models.ResearchMethod.method_id == models.PaperResearchMethod.method_id
        ).filter(
            models.PaperResearchMethod.paper_id == paper.paper_id
        ).all()
        paper_methods = [m[0] for m in method_names]
        
        # Calculate domain overlap
        domain_overlap = len(set(criteria.domains) & set(paper_domains)) if criteria.domains else 0
        
        # Calculate method overlap (combining collection and analysis methods)
        search_methods = criteria.data_collection_methods + criteria.data_analysis_methods
        method_overlap = len(set(search_methods) & set(paper_methods)) if search_methods else 0
        
        # Calculate weighted similarity score
        # Weight domains and methods based on presence in search criteria
        domain_weight = 1.0 if criteria.domains else 0
        method_weight = 1.0 if search_methods else 0
        
        # Avoid division by zero
        total_weight = domain_weight + method_weight
        if total_weight == 0:
            similarity_score = 0
        else:
            # Normalize the scores by the number of criteria in each category
            domain_score = domain_overlap / len(criteria.domains) if criteria.domains else 0
            method_score = method_overlap / len(search_methods) if search_methods else 0
            
            # Weighted average
            similarity_score = (domain_score * domain_weight + method_score * method_weight) / total_weight
        
        if similarity_score > 0:  # Only include papers with some similarity
            paper_scores.append((paper, similarity_score, paper_domains, paper_methods))
    
    # Sort by similarity score (descending)
    paper_scores.sort(key=lambda x: x[1], reverse=True)
    
    # Limit results
    paper_scores = paper_scores[:limit]
    
    # Format results
    results = []
    for paper, score, domains, methods in paper_scores:
        # Get paper authors
        author_records = db.query(models.Author).join(
            models.PaperAuthor,
            models.Author.author_id == models.PaperAuthor.author_id
        ).filter(
            models.PaperAuthor.paper_id == paper.paper_id
        ).all()
        
        authors = [{"author_id": author.author_id, "name": author.name} for author in author_records]
        
        results.append(PaperSimilarityResult(
            paper_id=paper.paper_id,
            title=paper.title,
            year=paper.year,
            doi=paper.doi,
            url=paper.url,
            domains=domains,
            research_methods=methods,
            authors=authors,
            similarity_score=score
        ))
    
    return results
