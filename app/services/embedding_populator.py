from app.database import SessionLocal
from app.models import Paper
from sentence_transformers import SentenceTransformer
import json
from tqdm import tqdm
import re

model_name = 'sentence-transformers/all-MiniLM-L6-v2'
embedding_model = SentenceTransformer(model_name)

def preprocess_text(text: str) -> str:
    """
    Minimal and effective preprocessing for semantic embeddings.
    - Strips extra whitespace and newlines
    - Keeps punctuation and casing for context
    """
    if not text:
        return ""
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)  # Normalize all whitespace to a single space
    return text

def get_embedding_for_text(text: str):
    """
    Generate an embedding from preprocessed text using the smaller model.
    """
    try:
        cleaned = preprocess_text(text)
        embedding = embedding_model.encode(cleaned, convert_to_numpy=True).tolist()
        return embedding
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

def embed_paper_abstract(abstract: str):
    """
    Wrapper to preprocess and embed an abstract.
    """
    if not abstract:
        return None
    return get_embedding_for_text(abstract)

def embed_all_paper_abstracts(batch_size: int = 50):
    """
    Iterate over all papers and update missing embeddings.
    """
    db = SessionLocal()
    stats = {
        'total': 0,
        'processed': 0,
        'successful': 0,
        'failed': 0
    }

    try:
        papers = db.query(Paper).filter(
            Paper.abstract.isnot(None)
            & Paper.embeddings.is_(None)
        ).all()

        stats['total'] = len(papers)
        print(f"\nFound {stats['total']} papers needing embeddings")

        # Batch processing
        for i in tqdm(range(0, len(papers), batch_size), desc="Processing batches"):
            batch = papers[i:i + batch_size]
            for paper in batch:
                try:
                    emb = embed_paper_abstract(paper.abstract)
                    if emb:
                        paper.embeddings = json.dumps(emb)
                        db.add(paper)
                        stats['successful'] += 1
                    else:
                        print(f"\nFailed to generate embedding for paper ID: {paper.paper_id}")
                        stats['failed'] += 1
                except Exception as e:
                    print(f"\nError processing paper ID {paper.paper_id}: {e}")
                    stats['failed'] += 1
                stats['processed'] += 1

            try:
                db.commit()
                print(f"\nCommitted batch. Progress: {stats['processed']}/{stats['total']}")
                print(f"Successful: {stats['successful']}, Failed: {stats['failed']}")
            except Exception as e:
                print(f"\nError committing batch: {e}")
                db.rollback()

    except Exception as e:
        print(f"Error during embedding generation: {e}")
        db.rollback()
    finally:
        print("\nFinal Statistics:")
        print(f"Total papers processed: {stats['processed']}/{stats['total']}")
        print(f"Successful embeddings: {stats['successful']}")
        print(f"Failed embeddings: {stats['failed']}")
        db.close()

if __name__ == "__main__":
    embed_all_paper_abstracts()
