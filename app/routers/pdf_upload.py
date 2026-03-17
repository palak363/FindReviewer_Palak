# app/routers/pdf_upload.py

from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Body
from sqlalchemy.orm import Session
import PyPDF2
import requests
import os
from urllib.parse import urlparse
import uuid
from pydantic import BaseModel
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import hashlib
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from ..database import get_db
from .. import models
from ..services.llm_extraction import extract_paper_info_from_text

router = APIRouter()

# Create a directory for downloaded papers if it doesn't exist
DOWNLOAD_DIR = "downloaded_papers"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

@router.post("/papers/upload-llm")
def upload_paper_llm(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    1) Accept PDF from user.
    2) Parse text from PDF.
    3) Call ChatGPT to extract domain + methods.
    4) Store or return the results.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    # Parse PDF to text
    try:
        pdf_reader = PyPDF2.PdfReader(file.file)
        all_text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                all_text += page_text + "\n"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing PDF: {e}")

    print(all_text,"debug")
    
    # Call the LLM to extract info
    extracted_info = extract_paper_info_from_text(all_text)
    # Get data from extracted info
    domains = extracted_info.get("domain", [])
    if isinstance(domains, str):
        # Split string into list if it's a comma-separated string
        domains = [d.strip() for d in domains.split(",")]
    data_collection_methods = extracted_info.get("data_collection_methods", [])
    data_analysis_methods = extracted_info.get("data_analysis_methods", [])
    authors = extracted_info.get("authors", [])

    # Create a new Paper record
    paper_title = extracted_info.get("title", file.filename)
    
    # Check if paper with same title exists to prevent duplicates
    existing_paper = db.query(models.Paper).filter(models.Paper.title == paper_title).first()
    if existing_paper:
        return {
            "paper_id": existing_paper.paper_id,
            "title": existing_paper.title,
            "domain": domains,
            "data_collection_methods": data_collection_methods,
            "data_analysis_methods": data_analysis_methods,
            "authors": authors
        }
        
    db_paper = models.Paper(
        title=paper_title,
        year=2025  # example, you can set this dynamically
    )
    db.add(db_paper)
    db.commit()
    db.refresh(db_paper)
    
    # Save each domain separately
    for domain in domains:
        from ..crud.profiles import assign_paper_domain
        assign_paper_domain(db, db_paper.paper_id, domain.strip())
    
    # Save research method information
    all_methods = data_collection_methods + data_analysis_methods
    
    # Save all research methods
    if all_methods:
        from ..crud.profiles import assign_paper_research_method
        for method in all_methods:
            assign_paper_research_method(db, db_paper.paper_id, method)
    
    # Save authors and associate them with this paper using improved author matching
    if authors:
        from ..crud.author_verification import get_best_author_match
        
        for author_name in authors:
            # Use our improved author matching function to find or create author
            author, is_new = get_best_author_match(db, author_name)
            
            # Create link between paper and author if it doesn't exist
            existing_link = db.query(models.PaperAuthor).filter(
                models.PaperAuthor.paper_id == db_paper.paper_id,
                models.PaperAuthor.author_id == author.author_id
            ).first()
            
            if not existing_link:
                paper_author = models.PaperAuthor(
                    paper_id=db_paper.paper_id,
                    author_id=author.author_id
                )
                db.add(paper_author)
                db.commit()

    # Extract title from extracted_info
    title = extracted_info.get("title", "Untitled Paper")
    
    # Debug log
    print(f"Paper title before returning response: {title}")
    
    return {
        "paper_id": db_paper.paper_id,
        "title": title,
        "domain": domain,
        "data_collection_methods": data_collection_methods,
        "data_analysis_methods": data_analysis_methods,
        "authors": authors
    }



# Add a Pydantic model for the URL request

class PaperUrlRequest(BaseModel):
    url: str

# Add a Pydantic model for the DOI verification request
class PaperDoiRequest(BaseModel):
    doi: str
    update_tags: bool = False  # Optional flag to update domains and methods
    domains: list = []
    data_collection_methods: list = []
    data_analysis_methods: list = []

@router.post("/papers/verify-by-doi")
def verify_paper_by_doi(request: PaperDoiRequest, db: Session = Depends(get_db)):
    """
    Verify if a paper with the given DOI exists in the database:
    1) Take DOI input
    2) Check if paper with DOI exists in database
    3) If exists, return paper information with authors
    4) If update_tags is True, update the paper's domains and research methods
    """
    doi = request.doi.strip()
    
    # Check if paper with this DOI exists
    existing_paper = db.query(models.Paper).filter(models.Paper.doi == doi).first()
    
    if not existing_paper:
        raise HTTPException(status_code=404, detail=f"Paper with DOI {doi} not found in database")
    
    # Get associated authors
    authors_query = (
        db.query(models.Author)
        .join(models.PaperAuthor, models.Author.author_id == models.PaperAuthor.author_id)
        .filter(models.PaperAuthor.paper_id == existing_paper.paper_id)
    )
    
    authors = authors_query.all()
    
    # If update_tags flag is set to True, update domains and methods
    if request.update_tags:
        # First, clear existing domains (optionally)
        if request.domains:
            # Delete existing domains
            db.query(models.PaperDomain).filter(
                models.PaperDomain.paper_id == existing_paper.paper_id
            ).delete()
            db.commit()
            
            # Add new domains
            from ..crud.profiles import assign_paper_domain
            for domain in request.domains:
                assign_paper_domain(db, existing_paper.paper_id, domain.strip())
        
        # Update research methods if provided
        if request.data_collection_methods or request.data_analysis_methods:
            # Delete existing research methods
            db.query(models.PaperResearchMethod).filter(
                models.PaperResearchMethod.paper_id == existing_paper.paper_id
            ).delete()
            db.commit()
            
            # Add new research methods
            from ..crud.profiles import assign_paper_research_method
            all_methods = request.data_collection_methods + request.data_analysis_methods
            for method in all_methods:
                assign_paper_research_method(db, existing_paper.paper_id, method)
    
    # Get current domains
    domains_query = (
        db.query(models.Domain.name)
        .join(models.PaperDomain, models.Domain.domain_id == models.PaperDomain.domain_id)
        .filter(models.PaperDomain.paper_id == existing_paper.paper_id)
    )
    domains = [domain[0] for domain in domains_query.all()]
    
    # Get current research methods
    methods_query = (
        db.query(models.ResearchMethod.name)
        .join(models.PaperResearchMethod, models.ResearchMethod.method_id == models.PaperResearchMethod.method_id)
        .filter(models.PaperResearchMethod.paper_id == existing_paper.paper_id)
    )
    research_methods = [method[0] for method in methods_query.all()]
    
    # Prepare response with paper details and authors
    return {
        "paper_id": existing_paper.paper_id,
        "title": existing_paper.title,
        "year": existing_paper.year,
        "doi": existing_paper.doi,
        "url": existing_paper.url,
        "domains": domains,
        "research_methods": research_methods,
        "authors": [{"author_id": author.author_id, "name": author.name} for author in authors],
        "verification_status": "verified"
    }

@router.post("/papers/analyze-from-url")
def analyze_paper_from_url(request: PaperUrlRequest, db: Session = Depends(get_db)):
    url = request.url
    filepath = None
    
    try:
        # Generate filename from URL
        doi = urlparse(url).path.split("/")[-1]
        pdf_filename = f"{doi}.pdf"
        filepath = os.path.join(DOWNLOAD_DIR, pdf_filename)
        
        print(f"Received URL: {url}")
        print(f"Download directory: {os.path.abspath(DOWNLOAD_DIR)}")
        
        # Check if file exists
        if os.path.exists(filepath):
            print(f"PDF already exists at {filepath}, skipping download")
        else:
            # --- 1) Configure Selenium for headless Chrome ---
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            
            # Add user agent to appear more like a regular browser
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
            
            # Enhanced PDF download preferences
            prefs = {
                "download.default_directory": os.path.abspath(DOWNLOAD_DIR),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True,
                "plugins.always_open_pdf_externally": True
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            # Create driver and download file
            driver = None
            try:
                driver = webdriver.Chrome(options=chrome_options)
                print("Chrome driver created successfully")  # Debug log
                
                print(f"Attempting to navigate to URL: {url}")  # Debug log
                driver.get(url)
                print("Successfully loaded URL")  # Debug log
                
                # Wait for potential redirects and PDF load - reduced from 5s to 2s
                time.sleep(2)
                
                # For ACM URLs, try to find and click the PDF download button
                if "dl.acm.org" in url:
                    try:
                        # Removed unnecessary 3s wait here
                        pdf_buttons = driver.find_elements("css selector", "a[title='PDF']")
                        if pdf_buttons:
                            print("Found PDF download button, attempting to click")  # Debug log
                            pdf_buttons[0].click()
                            time.sleep(3)  # Reduced from 7s to 3s - still enough for download to start
                    except Exception as e:
                        print(f"Error attempting to click PDF button: {str(e)}")  # Debug log
                
                # Wait for download - reduced from 10s to 5s
                time.sleep(5)
                
            except Exception as e:
                print(f"Error during download: {str(e)}")  # Debug log
                raise HTTPException(status_code=400, detail=f"Failed to download PDF: {str(e)}")
            finally:
                if driver:
                    driver.quit()
                    print("Chrome driver closed")  # Debug log

        # Process the PDF file
        
        time.sleep(5)  # Ensure file is fully downloaded
        
        print(f"Processing PDF file at {filepath}")

        
        
        with open(filepath, 'rb') as pdf_file:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            all_text = ""
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    all_text += page_text + "\n"

        # Extract info using LLM
        extracted_info = extract_paper_info_from_text(all_text)
        
        # Create paper record
        # Use LLM-extracted title if available, otherwise use URL basename
        paper_title = extracted_info.get("title", os.path.basename(url))
        
        # Extract DOI from URL
        doi = urlparse(url).path.split("/")[-1]

        doi = '10.1145/'+doi

        print(f"Extracted DOI: {doi}")  # Debug log
        
        # Try to find existing paper by DOI first
        existing_paper_by_doi = None
        if doi:
            existing_paper_by_doi = db.query(models.Paper).filter(models.Paper.doi == doi).first()
            
        if existing_paper_by_doi:
            print(f"Paper with DOI {doi} already exists, using existing paper")
            db_paper = existing_paper_by_doi
        else:
            # Create a new paper with DOI and URL
            db_paper = models.Paper(
                title=paper_title,
                year=2025,  # You can extract year from metadata if needed
                doi=doi,
                url=url
            )
            db.add(db_paper)
            db.commit()
            db.refresh(db_paper)
        
        # Handle domains as a list
        domains = extracted_info.get("domain", [])
        if isinstance(domains, str):
            # Split string into list if it's a comma-separated string
            domains = [d.strip() for d in domains.split(",")]
            
        # Save each domain separately
        for domain in domains:
            from ..crud.profiles import assign_paper_domain
            assign_paper_domain(db, db_paper.paper_id, domain.strip())
        
        # Save research method information
        data_collection_methods = extracted_info.get("data_collection_methods", [])
        data_analysis_methods = extracted_info.get("data_analysis_methods", [])
        
        # Combine all research methods
        all_methods = data_collection_methods + data_analysis_methods
        
        # Save all research methods
        if all_methods:
            # Import at the top level instead
            from ..crud.profiles import assign_paper_research_method
            for method in all_methods:
                assign_paper_research_method(db, db_paper.paper_id, method)
                
        # Save authors and associate them with this paper using improved author matching
        authors = extracted_info.get("authors", [])
        if authors:
            from ..crud.author_verification import get_best_author_match
            
            for author_name in authors:
                # Use our improved author matching function to find or create author
                author, is_new = get_best_author_match(db, author_name)
                
                # Create link between paper and author if it doesn't exist
                existing_link = db.query(models.PaperAuthor).filter(
                    models.PaperAuthor.paper_id == db_paper.paper_id,
                    models.PaperAuthor.author_id == author.author_id
                ).first()
                
                if not existing_link:
                    paper_author = models.PaperAuthor(
                        paper_id=db_paper.paper_id,
                        author_id=author.author_id
                    )
                    db.add(paper_author)
                    db.commit()
        
        # Get paper title
        paper_title = extracted_info.get("title")
        
        # Check if paper already exists to prevent duplicates
        if paper_title:
            existing_paper = db.query(models.Paper).filter(models.Paper.title == paper_title).first()
            if existing_paper:
                return {
                    "paper_id": existing_paper.paper_id,
                    "title": existing_paper.title,
                    "domain": domains,
                    "data_collection_methods": data_collection_methods,
                    "data_analysis_methods": data_analysis_methods,
                    "authors": extracted_info.get("authors", [])
                }
        
        return {
            "paper_id": db_paper.paper_id,
            "title": paper_title or "Untitled Paper",
            "domain": domains,
            "data_collection_methods": data_collection_methods,
            "data_analysis_methods": data_analysis_methods,
            "authors": extracted_info.get("authors", [])
        }

    except Exception as e:
        print(f"Error processing the PDF file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing the PDF file: {str(e)}")
    finally:
        print("Finished processing the PDF file.")



