# app/services/abstract_populator.py

import random
import time
import urllib.parse
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import Paper

def get_chrome_options_without_proxy():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    )
    return chrome_options

def fetch_acm_full_abstract(acm_url: str, page_wait: int = 5) -> str:
    """
    Loads an ACM Digital Library page and extracts the full abstract.
    It first tries the primary selector, then fallback selectors,
    and finally checks for a PDF link to indicate that only a PDF is available.
    """
    chrome_options = get_chrome_options_without_proxy()
    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(acm_url)
        time.sleep(page_wait + random.uniform(0, 3))
        
        try:
            abstract_element = driver.find_element(By.CSS_SELECTOR, "section#abstract div[role='paragraph']")
            full_abstract = abstract_element.text.strip()
            if full_abstract:
                return full_abstract
        except NoSuchElementException:
            pass
        
        try:
            abstract_element = driver.find_element(By.CSS_SELECTOR, "div.abstractSection")
            full_abstract = abstract_element.text.strip()
            if full_abstract:
                return full_abstract
        except NoSuchElementException:
            pass
        
        try:
            abstract_element = driver.find_element(By.CSS_SELECTOR, "div#abstracts div[role='paragraph']")
            full_abstract = abstract_element.text.strip()
            if full_abstract:
                return full_abstract
        except NoSuchElementException:
            pass
        
        try:
            pdf_link = driver.find_element(By.CSS_SELECTOR, "a[href*='pdf']")
            if pdf_link:
                return "Abstract not available; paper provided only as PDF/image."
        except NoSuchElementException:
            pass
        
        return None
    except Exception as e:
        raise e
    finally:
        driver.quit()

def fetch_acm_abstract_with_retry(acm_url: str, max_retries: int = 3, initial_wait: int = 5) -> str:
    """
    Attempts to fetch the abstract using a retry mechanism with exponential backoff.
    """
    wait_time = initial_wait
    attempt = 0
    while attempt < max_retries:
        try:
            abstract = fetch_acm_full_abstract(acm_url, page_wait=wait_time)
            if abstract:
                return abstract
            else:
                raise Exception("Abstract extraction returned empty.")
        except Exception as e:
            print(f"Attempt {attempt+1} failed for {acm_url}: {e}")
            attempt += 1
            time.sleep(wait_time)
            wait_time *= 2
    return None

def populate_all_abstracts(batch_size: int = 30):
    """
    Processes papers in batches from the database.
    For each paper with a DOI, constructs the ACM URL,
    attempts to fetch the abstract using retries, and updates the database.
    If abstract extraction fails, uses the paper's title as a fallback.
    A tqdm progress bar monitors progress, and a counter tracks successful extractions.
    """
    session: Session = SessionLocal()
    total_papers = 0
    abstracts_fetched = 0
    
    try:
        papers = session.query(Paper).filter(Paper.doi.isnot(None)).all()
        if not papers:
            print("No papers with DOIs found in the database.")
            return
        
        total_papers = len(papers)
        print(f"Total papers to process: {total_papers}\n")
        
        for i in tqdm(range(0, total_papers, batch_size), desc="Processing batches"):
            batch = papers[i:i+batch_size]
            for paper in batch:
                doi = paper.doi.strip()
                acm_url = "https://dl.acm.org/doi/" + urllib.parse.quote(doi)
                print(f"\n--- Processing Paper DOI: {doi} ---")
                print(f"ACM URL: {acm_url}")
                abstract_text = fetch_acm_abstract_with_retry(acm_url)
                if abstract_text:
                    print("Abstract extracted successfully.")
                    paper.abstract = abstract_text
                    abstracts_fetched += 1
                else:
                    if hasattr(paper, 'title') and paper.title:
                        print("Abstract extraction failed; using paper title as fallback.")
                        paper.abstract = paper.title
                    else:
                        print("Abstract extraction failed; using default placeholder.")
                        paper.abstract = "Abstract not available."
                session.add(paper)
            session.commit()
            print(f"Batch committed. {abstracts_fetched} abstracts fetched so far.")
            time.sleep(random.uniform(5, 10))
        
        print("\nDatabase update complete.")
        print(f"Abstracts successfully fetched for {abstracts_fetched} out of {total_papers} papers.")
    except Exception as e:
        session.rollback()
        print("Error populating abstracts:", e)
    finally:
        session.close()

if __name__ == "__main__":
    populate_all_abstracts(batch_size=30)







# import random
# import time
# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.common.by import By
# from selenium.common.exceptions import TimeoutException, NoSuchElementException
# from sqlalchemy.orm import Session
# from app.database import SessionLocal
# from app.models import Paper

# def fetch_acm_full_abstract(acm_url: str) -> str:
#     """
#     Uses Selenium to load an ACM Digital Library page and extract the full abstract.
#     It first attempts to locate the abstract using a CSS selector targeting a section with id "abstract"
#     and a child div with role "paragraph". If not found, it falls back to try a selector for a generic
#     abstract container. It also handles timeouts and cases where the page may be a PDF or image-only page.
#     """
#     chrome_options = Options()
#     chrome_options.add_argument("--headless")
#     chrome_options.add_argument("--disable-gpu")
#     chrome_options.add_argument("--no-sandbox")
#     chrome_options.add_argument(
#         "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
#         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
#     )
    
#     driver = webdriver.Chrome(options=chrome_options)
#     # Set a page load timeout (in seconds)
#     driver.set_page_load_timeout(120)
    
#     try:
#         try:
#             driver.get(acm_url)
#         except TimeoutException:
#             print(f"Timeout loading page: {acm_url}. This may indicate the page is a PDF or image-only page.")
#             return None

#         # Wait briefly to ensure dynamic content loads
#         time.sleep(5)
        
#         try:
#             # First, try to locate the abstract using a precise selector (based on your provided HTML)
#             abstract_element = driver.find_element(By.CSS_SELECTOR, "section#abstract div[role='paragraph']")
#             full_abstract = abstract_element.text.strip()
#             if full_abstract:
#                 return full_abstract
#         except NoSuchElementException:
#             # Fallback: try a generic selector that might capture abstract content
#             try:
#                 abstract_element = driver.find_element(By.CSS_SELECTOR, "div.abstractSection")
#                 full_abstract = abstract_element.text.strip()
#                 if full_abstract:
#                     return full_abstract
#             except NoSuchElementException:
#                 print("Abstract element not found. This page may not have an abstract or might display a PDF/image instead.")
#                 return None

#     except Exception as e:
#         print(f"Error extracting abstract from {acm_url}: {e}")
#         return None
#     finally:
#         driver.quit()

# def print_random_acm_abstracts():
#     """
#     Queries the database for all Paper records with a non-null DOI,
#     randomly selects five papers, constructs their ACM Digital Library URLs,
#     and prints the extracted full abstract for each.
#     """
#     session: Session = SessionLocal()
#     try:
#         papers = session.query(Paper).filter(Paper.doi.isnot(None)).all()
#         if not papers:
#             print("No papers with DOIs found in the database.")
#             return
        
#         # Randomly select 5 papers (or fewer if less exist)
#         random_papers = random.sample(papers, 5) if len(papers) >= 5 else papers
        
#         for paper in random_papers:
#             doi = paper.doi.strip()
#             acm_url = "https://dl.acm.org/doi/" + doi
#             print(f"\n--- Paper DOI: {doi} ---")
#             print(f"ACM URL: {acm_url}")
#             # print paper title
#             print(f"Title: {paper.title}")
#             abstract_text = fetch_acm_full_abstract(acm_url)
#             if abstract_text:
#                 print("Extracted Full Abstract:")
#                 print(abstract_text)
#             else:
#                 print("No abstract extracted from the publication page.")
#     except Exception as e:
#         print("Error querying the database:", e)
#     finally:
#         session.close()

# if __name__ == "__main__":
#     print_random_acm_abstracts()
