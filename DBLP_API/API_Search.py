import requests
import json
import time
import os
from collections import defaultdict

def get_cache_filename(conference):
    return f"cache_{conference.lower()}_papers.json"

def load_from_cache(conference):
    cache_file = get_cache_filename(conference)
    if os.path.exists(cache_file):
        with open(cache_file, 'r') as f:
            data = json.load(f)
            print(f"Loaded {len(data['result']['hits']['hit'])} papers from cache")
            return data
    return None

def save_to_cache(conference, data):
    cache_file = get_cache_filename(conference)
    with open(cache_file, 'w') as f:
        json.dump(data, f)
    print(f"Cached {len(data['result']['hits']['hit'])} papers to {cache_file}")

def get_all_publications(conference):
    cached_data = load_from_cache(conference)
    if cached_data:
        return cached_data
    total_collected = 0
    max_retries = 5 
    base_wait_time = 30

    current_year = time.localtime().tm_year
    start_year = int(input(f"Enter start year (e.g., 1980 - CHI start): "))
        
    # Initialize all_data structure
    all_data = {'result': {'hits': {'hit': []}}}

    for year in range(start_year, current_year + 1):
        offset = 0
        batch_size = 1000
        year_records = []
            
        # Add initial delay between years
        time.sleep(base_wait_time)
            
        while True:
            retry_count = 0
            while retry_count < max_retries:
                try:
                    url = "https://dblp.org/search/publ/api"
                    params = {
                        "q": f"venue:{conference} year:{year}",
                        "format": "json",
                        "h": str(batch_size),
                        "f": str(offset)
                    }
                        
                    print(f"Fetching {year} results {offset} to {offset + batch_size}...")
                    response = requests.get(url, params=params, timeout=30)
                        
                    if response.status_code == 429:
                        wait_time = base_wait_time * (2 ** retry_count)
                        print(f"Rate limit hit. Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                        retry_count += 1
                        continue
                            
                    response.raise_for_status()
                        
                    data = response.json()
                    current_hits = data.get('result', {}).get('hits', {}).get('hit', [])
                        
                    if not current_hits:
                        break
                            
                    year_records.extend(current_hits)
                    total_collected += len(current_hits)
                    print(f"Total papers collected so far: {total_collected}")
                        
                    offset += batch_size
                    time.sleep(base_wait_time)
                    break
                        
                except (requests.exceptions.RequestException, json.JSONDecodeError) as e:
                    print(f"Error fetching data: {str(e)}")
                    retry_count += 1
                    if retry_count < max_retries:
                        wait_time = base_wait_time * (2 ** retry_count)
                        print(f"Retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                        
            if retry_count == max_retries:
                print(f"Failed to fetch data for {year} after {max_retries} retries")
                time.sleep(base_wait_time * 2)
                break
                    
            if not current_hits:
                break
        
        # After each year, update all_data and save to cache
        all_data['result']['hits']['hit'].extend(year_records)
        print(f"Caching data after completing year {year}...")
        save_to_cache(conference, all_data)
        
    return all_data



def extract_author_counts(json_data):
    author_counts = defaultdict(int)
    hits = json_data.get('result', {}).get('hits', {}).get('hit', [])
    print(f"Processing {len(hits)} publications")
    
    for hit in hits:
        info = hit.get('info', {})
        authors = info.get('authors', {}).get('author', [])
        if isinstance(authors, dict):
            authors = [authors]
        for author in authors:
            if isinstance(author, dict):
                author_name = author.get('text', '')
                if author_name:
                    author_counts[author_name] += 1
    return dict(author_counts)

def filter_authors(author_counts, min_publications):
    return {author: count for author, count in author_counts.items() 
            if count >= min_publications}

def filter_publications_by_keyword(json_data, keyword):
    keyword_hits = []
    hits = json_data.get('result', {}).get('hits', {}).get('hit', [])
    keyword = keyword.lower()
    
    for hit in hits:
        info = hit.get('info', {})
        title = info.get('title', "").lower()
        if keyword in title:
            keyword_hits.append(hit)
    return keyword_hits

def get_author_papers(papers, author_name):
    author_papers = []
    for paper in papers:
        info = paper.get('info', {})
        authors = info.get('authors', {}).get('author', [])
        if isinstance(authors, dict):
            authors = [authors]
        
        paper_authors = [a.get('text', '') if isinstance(a, dict) else a for a in authors]
        if author_name in paper_authors:
            author_papers.append(info.get('title', 'No title'))
    return author_papers

def get_author_details_from_dblp(author_name):
    """Fetch author details from DBLP API"""
    url = "https://dblp.org/search/author/api"
    params = {
        "q": author_name,
        "format": "json",
        "h": "1"
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        data = response.json()
        hits = data.get('result', {}).get('hits', {}).get('hit', [])
        if hits:
            return hits[0].get('info', {})
    return None

def main():
    try:
        # Get conference input
        conference = input("Enter conference name (e.g., CHI): ").strip()
        
        # Step 1: Get all publications
        print(f"\n1. Retrieving {conference} publications...")
        conference_data = get_all_publications(conference)
        total_papers = len(conference_data['result']['hits']['hit'])
        print(f"Retrieved {total_papers} publications")
        
        # Step 2: Process authors
        print("\n2. Processing authors...")
        author_counts = extract_author_counts(conference_data)
        print(f"Found {len(author_counts)} unique authors")
        
        # Step 3: Get minimum publications threshold
        min_pubs = int(input("\nEnter minimum publications count: "))
        filtered_authors = filter_authors(author_counts, min_pubs)
        print(f"Authors with {min_pubs}+ publications: {len(filtered_authors)}")
        
        # Step 4: Get keyword and filter papers
        keyword = input("\nEnter keyword to filter publications: ").strip()
        keyword_papers = filter_publications_by_keyword(conference_data, keyword)
        print(f"Found {len(keyword_papers)} papers about '{keyword}'")
        
        # Step 5: Get number of authors to display
        num_authors = int(input("\nEnter number of authors to show: "))
        
        # Step 6: Process and display results
        print(f"\nTop {num_authors} authors who have:")
        print(f"- At least {min_pubs} publications in {conference}")
        print(f"- Papers containing '{keyword}'")
        print("\nResults:")
        
        relevant_authors = defaultdict(int)
        for paper in keyword_papers:
            info = paper.get('info', {})
            authors = info.get('authors', {}).get('author', [])
            if isinstance(authors, dict):
                authors = [authors]
            
            for author in authors:
                author_name = author.get('text', '') if isinstance(author, dict) else author
                if author_name in filtered_authors:
                    relevant_authors[author_name] += 1
        
        sorted_authors = sorted(relevant_authors.items(), key=lambda x: x[1], reverse=True)[:num_authors]
        
        for i, (author, keyword_count) in enumerate(sorted_authors, 1):
            total_count = author_counts[author]
            print(f"\n{i}. {author}")
            print(f"   Total publications in {conference}: {total_count}")
            print(f"   Papers with '{keyword}': {keyword_count}")
            print("   Relevant paper titles:")
            for title in get_author_papers(keyword_papers, author):
                print(f"   - {title}")

            # Fetch and display author details from DBLP
            author_info = get_author_details_from_dblp(author)
            if author_info:
                print("\n   Author Details:")
                print(f"   DBLP URL: {author_info.get('url', 'N/A')}")
                print(f"   Affiliations: {author_info.get('notes', {}).get('note', 'N/A')}")
            
    except ValueError as e:
        print(f"Error: Please enter valid numeric values for counts")
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()



# import json
# from collections import defaultdict

# def restructure_json_by_year(input_file, output_file):
#     # Read the input JSON file
#     with open(input_file, 'r') as f:
#         data = json.load(f)

#     # Create a defaultdict to store papers by year
#     papers_by_year = defaultdict(list)

#     # Group papers by year
#     for paper in data['result']['hits']['hit']:
#         year = paper['info']['year']
#         # if venue = CHI only then add to papers_by_year
#         if 'venue' in paper['info'] and paper['info']['venue'] == 'CHI':
#             papers_by_year[year].append(paper)
        

#     # Create new JSON structure
#     restructured_data = {
#         'papers_by_year': {
#             year: {
#                 'count': len(papers),
#                 'papers': papers
#             }
#             for year, papers in sorted(papers_by_year.items())
#         }
#     }

#     # Write the restructured JSON
#     with open(output_file, 'w') as f:
#         json.dump(restructured_data, f, indent=2)

# # Usage
# input_file = '/Users/dhyanpatel/Desktop/BTP_dblp_dataset/cache_chi_papers.json'
# output_file = '/Users/dhyanpatel/Desktop/BTP_dblp_dataset/chi_papers_by_year.json'
# restructure_json_by_year(input_file, output_file)


