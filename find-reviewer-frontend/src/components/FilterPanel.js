// src/components/FilterPanel.js
import React from "react";
import { fetchSearchResults, fetchSemanticSearchResults } from "../services/api";

/**
 * A panel containing form inputs for filtering authors, 
 * plus a toggle between standard (title-based) and semantic search.
 */
function FilterPanel({ filters, setFilters, setResults }) {
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState(null);
  const [useSemanticSearch, setUseSemanticSearch] = React.useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      let data;
      if (useSemanticSearch) {
        data = await fetchSemanticSearchResults({
          query: filters.keyword,
          minPublications: parseInt(filters.minPublications, 10) || 1,
          topN: parseInt(filters.topAuthors, 10) || 10,
          startYear: parseInt(filters.startYear, 10) || null,
        });
      } else {
        data = await fetchSearchResults({
          keyword: filters.keyword,
          minPublications: parseInt(filters.minPublications, 10) || 1,
          topAuthors: parseInt(filters.topAuthors, 10) || 10,
        });
      }
      setResults(data);
    } catch (err) {
      setError("Failed to fetch results. Please try again.");
      console.error("Search error:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="filter-panel">
      <h2>Search Filters</h2>
      <form onSubmit={handleSubmit}>
        <label>Query / Keyword:</label>
        <input
          type="text"
          placeholder="Enter keyword or query"
          value={filters.keyword}
          onChange={(e) => setFilters({ ...filters, keyword: e.target.value })}
        />

        <label>Minimum Publications:</label>
        <input
          type="number"
          placeholder="Minimum publications"
          value={filters.minPublications}
          onChange={(e) =>
            setFilters({ ...filters, minPublications: e.target.value })
          }
        />

        <label>Top Authors:</label>
        <input
          type="number"
          placeholder="Top N authors"
          value={filters.topAuthors}
          onChange={(e) =>
            setFilters({ ...filters, topAuthors: e.target.value })
          }
        />

        <label>Start Year (Semantic only):</label>
        <input
          type="number"
          placeholder="e.g. 2018"
          value={filters.startYear || ""}
          onChange={(e) =>
            setFilters({ ...filters, startYear: e.target.value })
          }
        />

        <div className="semantic-search-container">
          <input
            type="checkbox"
            id="semantic-search"
            checked={useSemanticSearch}
            onChange={(e) => setUseSemanticSearch(e.target.checked)}
          />
          <label htmlFor="semantic-search">Use Semantic Search?</label>
        </div>

        <button type="submit" disabled={loading}>
          {loading ? "Searching..." : "Search"}
        </button>
      </form>
      {error && <div className="error-message">{error}</div>}
    </div>
  );
}

export default FilterPanel;
