# FindReviewer

A sophisticated academic paper reviewer matching system that leverages AI to connect research papers with qualified reviewers based on expertise domains and research methodologies.

## Overview

FindReviewer addresses a critical challenge in academic publishing: matching submitted papers with the most qualified reviewers. Traditional reviewer assignment processes often rely on basic keyword matching or manual selection, which can be time-consuming and imprecise. FindReviewer uses advanced natural language processing and machine learning techniques to analyze research papers, extract relevant information, and identify potential reviewers with the appropriate expertise.

### Key Features

- **Intelligent Paper Analysis**: Automatically extracts domains, methods, and author information from PDF papers
- **Smart Author Verification**: Prevents duplicate author profiles by matching name variations
- **DOI-Based Paper Verification**: Uses Digital Object Identifiers to accurately link papers to proper sources
- **Expertise Quantification**: Measures reviewer expertise across domains and methodologies
- **Semantic Search**: Finds matching experts based on conceptual similarity, not just keywords
- **User-Friendly Interface**: Clean React frontend for easy interaction

## Project Architecture

FindReviewer follows a modern full-stack architecture:

- **Backend**: Python FastAPI application with SQLAlchemy ORM
- **Frontend**: React with Material-UI components
- **Database**: PostgreSQL for structured data storage
- **AI Services**: LLM integration via OpenAI API and sentence-transformers for embeddings

### System Components

1. **Paper Ingestion Pipeline**: Supports both direct PDF uploads and URL-based fetching
2. **Information Extraction Service**: Uses LLMs to analyze paper content
3. **Author Verification System**: Maintains clean author records with sophisticated matching
4. **Search System**: Supports both keyword-based and semantic search
5. **Profile Management**: Displays author expertise with visualizations

## Installation and Setup

### Prerequisites

- Python 3.8+
- Node.js 14+
- PostgreSQL 12+
- Chrome/Chromium browser (for Selenium web scraping)

### Backend Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/FindReviewer.git
   cd FindReviewer
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables by creating a `.env` file:
   ```
   OPENROUTER_API_KEY=your_openai_api_key
   OPENROUTER_REFERER=http://localhost:3000
   OPENROUTER_TITLE=FindReviewer
   ```

5. Set up PostgreSQL database using pgAdmin 4:
   
   a. Install and open pgAdmin 4 (PostgreSQL's management tool)
   
   b. Create a new database:
      - Right-click on "Databases" and select "Create" > "Database"
      - Name it "findreviewer"
      - Click "Save"
   
   c. Restore the database from the provided SQL file:
      - Right-click on the "findreviewer" database
      - Select "Restore..."
      - In the "Filename" field, browse and select the `Final_Database.sql` file included in the project root
      - In the "Format" dropdown, select "Custom or tar"
      - Click "Restore" to import all tables, relations, and data
   
   d. Configure database connection in the project:
      - Create a `.env` file in the project root with your PostgreSQL credentials.

6. Start the backend server:
   ```bash
   cd FindReviewer
   uvicorn app.main:app --reload
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd find-reviewer-frontend
   ```

2. Install Node.js dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

4. The application should now be running at:
   - Backend: http://localhost:8000
   - Frontend: http://localhost:3000

## Usage Guide

### Uploading Papers

Papers can be added to the system in two ways:

1. **Direct PDF Upload**:
   - Navigate to the Upload section
   - Select a PDF file from your system
   - The system will process and extract information automatically

2. **URL-based Analysis**:
   - Provide a URL to a paper (e.g., from ACM Digital Library)
   - The system will download, process, and extract information

### Finding Reviewers

1. **Keyword Search**:
   - Enter paper titles or author names in the search box
   - Filter results by publication count or year

2. **Semantic Search**:
   - Enter a research topic or description
   - The system will find experts based on semantic similarity

### Author Profile Verification

1. **DOI Verification**:
   - Enter a paper's DOI to verify its existence in the database
   - View associated authors and paper details
   - Optionally update domain tags and research methods

2. **Author Merging**:
   - Identify potential duplicate author profiles
   - Use the verification system to merge records

## Data Sources and Integration

FindReviewer can ingest academic paper information from:

1. **Manual Uploads**: Direct PDF uploads from users
2. **Digital Libraries**: URLs from sources like ACM Digital Library
3. **DBLP API**: Bulk import from DBLP computer science bibliography

## Technical Details

### API Documentation

The FastAPI backend provides automatic documentation at:
- API Docs: http://localhost:8000/api/docs
- OpenAPI Schema: http://localhost:8000/api/openapi.json

### Database Schema

The database includes the following main tables:
- `papers`: Research paper information with metadata
- `authors`: Academic author profiles
- `domains`: Research domains/fields
- `research_methods`: Data collection and analysis techniques
- Relationship tables: `paper_author`, `paper_domain`, `paper_research_method`

### AI Integration

- **LLM Extraction**: Uses OpenAI API to extract structured information from papers
- **Semantic Embeddings**: Uses sentence-transformers to generate vector representations
- **Author Matching**: Uses a sophisticated algorithm to match author name variations

## Acknowledgments

- The academic community for feedback and testing
- The Melange Research Lab for supporting this project
- FastAPI, React, and other open source libraries used in this project
