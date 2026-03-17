# main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine
from . import models
from .routers import papers, authors

# <-- ADDED: import your routers
from .routers import pdf_upload, profiles, papers_json_search

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FindReviewer API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include existing routers
app.include_router(
    authors.router,
    prefix="/api",
    tags=["authors"]
)

app.include_router(
    papers.router,
    prefix="/api",
    tags=["papers"]
)

# <-- ADDED: include the pdf_upload router
app.include_router(
    pdf_upload.router,
    prefix="/api",
    tags=["upload"]
)

# <-- ADDED: include the profiles router
app.include_router(
    profiles.router,
    prefix="/api",
    tags=["profiles"]
)

# <-- ADDED: include the papers_json_search router
app.include_router(
    papers_json_search.router,
    prefix="/api",
    tags=["papers_json_search"]
)

@app.get("/")
def root():
    return {"message": "Hello from FindReviewer"}
