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
    
    all_data = {'result': {'hits': {'hit': []}}}

    for year in range(start_year, current_year + 1):
        offset = 0
        batch_size = 1000
        year_records = []
        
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
                    
                    filtered_hits = [hit for hit in current_hits 
                                   if 'venue' in hit.get('info', {}) and 
                                      'Extended Abstracts' not in hit['info']['venue'] and
                                      conference in hit['info']['venue']]
                    
                    year_records.extend(filtered_hits)
                    total_collected += len(filtered_hits)
                    print(f"Total valid {conference} papers collected so far: {total_collected}")
                    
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
        
        all_data['result']['hits']['hit'].extend(year_records)
        print(f"Caching data after completing year {year}...")
        save_to_cache(conference, all_data)
        
    return all_data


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

def restructure_json_by_year(input_file, output_file):
    with open(input_file, 'r') as f:
        data = json.load(f)
    
    papers_by_year = defaultdict(list)
    
    for paper in data['result']['hits']['hit']:
        year = paper['info']['year']
        if 'venue' in paper['info'] and 'Extended Abstracts' not in paper['info']['venue']:
            papers_by_year[year].append(paper)
    
    restructured_data = {
        'papers_by_year': {
            year: {
                'count': len(papers),
                'papers': papers
            }
            for year, papers in sorted(papers_by_year.items())
        }
    }
    
    with open(output_file, 'w') as f:
        json.dump(restructured_data, f, indent=2)
    
    print(f"Restructured data saved to {output_file}")
def display_filtered_results(json_file, conference):
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    # Calculate total publications
    total_count = sum(year_data['count'] for year_data in data['papers_by_year'].values())
    
    # Get keyword filter
    keyword = input("Enter a keyword to filter papers by title (case-insensitive): ").lower()
    filtered_papers = []
    for year, year_data in data['papers_by_year'].items():
        for paper in year_data['papers']:
            title = paper['info'].get('title', '').lower()
            if keyword in title:
                filtered_papers.append(paper)
    keyword_count = len(filtered_papers)
    
    # Get display parameters
    try:
        min_publications = int(input("Enter minimum number of publications for authors: "))
    except ValueError:
        min_publications = 1
    
    try:
        top_n = int(input("Enter number of top authors to display: "))
    except ValueError:
        top_n = 10

    # Process authors
    author_counts = defaultdict(int)
    author_papers = defaultdict(list)
    
    for paper in filtered_papers:
        authors = paper['info'].get('authors', {}).get('author', [])
        if isinstance(authors, dict):
            authors = [authors]
        
        title = paper['info'].get('title', 'No title')
        for author in authors:
            author_name = author.get('text', '') if isinstance(author, dict) else author
            author_counts[author_name] += 1
            if keyword.lower() in title.lower():
                author_papers[author_name].append(title)
    
    # Filter and sort authors
    filtered_authors = {author: count for author, count in author_counts.items() if count >= min_publications}
    sorted_authors = sorted(filtered_authors.items(), key=lambda x: (-x[1], x[0]))
    
    # Display results
    print(f"\nTotal publications in {conference}: {total_count}")
    print(f"Papers containing '{keyword}': {keyword_count}")
    
    print("\nTop Authors and their keyword-related papers:")
    for author, count in sorted_authors[:top_n]:
        print(f"\n{author}: {count} publications")
        print("   Relevant paper titles:")
        for title in author_papers[author]:
            print(f"   - {title}")

        author_info = get_author_details_from_dblp(author)
        if author_info:
            print("\n   Author Details:")
            print(f"   DBLP URL: {author_info.get('url', 'N/A')}")
            print(f"   Affiliations: {author_info.get('notes', {}).get('note', 'N/A')}")
            

if __name__ == "__main__":
    conference = "CHI"
    conference_data = get_all_publications(conference)
    output_file = f"{conference.lower()}_main_papers_filtered.json"
    restructure_json_by_year(get_cache_filename(conference), output_file)
    display_filtered_results(output_file, conference)
