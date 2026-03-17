# app/crud/__init__.py
# Make app.crud a proper package

from .authors import search_authors
from .profiles import (
    get_author_by_id,
    get_author_papers,
    get_author_domains,
    get_author_research_methods,
    assign_paper_domain,
    assign_paper_research_method
)
