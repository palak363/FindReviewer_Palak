# app/crud/author_verification.py

from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Tuple
from .. import models

def search_authors_by_name(db: Session, name: str, limit: int = 10):
    """
    Search for authors by name with fuzzy matching.
    This helps find authors with similar names or variations.
    """
    # First try exact match
    authors = db.query(models.Author).filter(
        func.lower(models.Author.name) == func.lower(name)
    ).limit(limit).all()
    
    # If no exact match, try a more fuzzy search
    if not authors:
        authors = db.query(models.Author).filter(
            models.Author.name.ilike(f"%{name}%")
        ).limit(limit).all()
    
    return authors


def get_or_create_author(db: Session, name: str):
    """
    Get an existing author by name or create a new one if not exists.
    Performs smart matching to avoid creating duplicate authors.
    
    Returns: (author object, bool indicating if created)
    """
    # Clean the name and remove any trailing/leading whitespace
    clean_name = name.strip()
    
    # First, try exact case-insensitive match
    author = db.query(models.Author).filter(
        func.lower(models.Author.name) == func.lower(clean_name)
    ).first()
    
    if author:
        return author, False
    
    # Try with common name variations for academic papers
    # Look for name + identifier pattern (e.g., "John Smith 0001")
    base_name = clean_name.split(" 0")[0]  # Remove potential numeric identifier
    if base_name != clean_name:
        author = db.query(models.Author).filter(
            models.Author.name.ilike(f"{base_name}%")
        ).first()
        
        if author:
            return author, False
    
    # Check if we match "Name Surname" vs "Surname, Name"
    if "," in clean_name:
        # Format: "Surname, Name" -> try "Name Surname"
        parts = clean_name.split(",")
        if len(parts) == 2:
            alternative_name = f"{parts[1].strip()} {parts[0].strip()}"
            author = db.query(models.Author).filter(
                func.lower(models.Author.name) == func.lower(alternative_name)
            ).first()
            
            if author:
                return author, False
    else:
        # Format: "Name Surname" -> try "Surname, Name"
        parts = clean_name.split()
        if len(parts) >= 2:
            alternative_name = f"{parts[-1]}, {' '.join(parts[:-1])}"
            author = db.query(models.Author).filter(
                func.lower(models.Author.name) == func.lower(alternative_name)
            ).first()
            
            if author:
                return author, False
    
    # If no match found, create a new author
    author = models.Author(name=clean_name)
    db.add(author)
    db.commit()
    db.refresh(author)
    return author, True


def merge_author_records(db: Session, primary_author_id: int, duplicate_author_id: int):
    """
    Merge a duplicate author record into the primary author record.
    All papers associated with the duplicate will be reassigned to the primary.
    
    Returns: True if successful, False otherwise
    """
    try:
        # Get all paper associations for the duplicate author
        duplicate_papers = db.query(models.PaperAuthor).filter(
            models.PaperAuthor.author_id == duplicate_author_id
        ).all()
        
        # For each paper, check if primary author already has it
        for paper_author in duplicate_papers:
            existing = db.query(models.PaperAuthor).filter(
                models.PaperAuthor.author_id == primary_author_id,
                models.PaperAuthor.paper_id == paper_author.paper_id
            ).first()
            
            # If primary author doesn't have this paper, reassign it
            if not existing:
                # Create new link
                new_link = models.PaperAuthor(
                    paper_id=paper_author.paper_id,
                    author_id=primary_author_id
                )
                db.add(new_link)
            
            # Delete the duplicate paper-author link
            db.delete(paper_author)
        
        # Delete the duplicate author
        duplicate_author = db.query(models.Author).filter(
            models.Author.author_id == duplicate_author_id
        ).first()
        
        if duplicate_author:
            db.delete(duplicate_author)
            
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        print(f"Error merging authors: {e}")
        return False


def get_best_author_match(db: Session, author_name: str) -> Tuple[models.Author, bool]:
    """
    Find the best matching author from the database or create a new one.
    Uses sophisticated matching to avoid duplicates.
    
    Returns: (author object, bool indicating if created)
    """
    # First try exact match
    author = db.query(models.Author).filter(
        func.lower(models.Author.name) == func.lower(author_name.strip())
    ).first()
    
    if author:
        return author, False
    
    # Try name variations for academic authors
    name_variations = []
    
    # Original name without numbers or specifiers
    base_name = author_name.strip().split(" 0")[0]
    name_variations.append(base_name)
    
    # Add with "0001" suffix if not present (common in academic databases)
    if "0001" not in author_name and " 000" not in author_name:
        name_variations.append(f"{base_name} 0001")
    
    # Try all name variations
    for variation in name_variations:
        author = db.query(models.Author).filter(
            func.lower(models.Author.name) == func.lower(variation)
        ).first()
        
        if author:
            return author, False
    
    # If still no match, try more fuzzy search
    authors = db.query(models.Author).filter(
        models.Author.name.ilike(f"{base_name}%")
    ).all()
    
    if authors:
        # Sort by publication count to get the most established author
        author_with_counts = []
        for auth in authors:
            pub_count = db.query(models.PaperAuthor).filter(
                models.PaperAuthor.author_id == auth.author_id
            ).count()
            author_with_counts.append((auth, pub_count))
        
        # Return the author with most publications
        if author_with_counts:
            author_with_counts.sort(key=lambda x: x[1], reverse=True)
            return author_with_counts[0][0], False
    
    # If no match found, create new author
    new_author = models.Author(name=author_name.strip())
    db.add(new_author)
    db.commit()
    db.refresh(new_author)
    return new_author, True
