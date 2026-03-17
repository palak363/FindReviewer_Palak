// src/components/AuthorNameSearch.js
import React, { useState } from 'react';
import { searchAuthorsByName } from '../services/api';
import AuthorProfile from './AuthorProfile';

function AuthorNameSearch() {
  const [searchQuery, setSearchQuery] = useState('');
  const [authors, setAuthors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedAuthorId, setSelectedAuthorId] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    try {
      setLoading(true);
      setError(null);
      const result = await searchAuthorsByName(searchQuery);
      setAuthors(result.authors);
      // If no authors found, show a message
      if (result.authors.length === 0) {
        setError('No authors found matching that name.');
      }
    } catch (err) {
      setError('Failed to search for authors. Please try again.');
      console.error('Error searching authors:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAuthorClick = (authorId) => {
    setSelectedAuthorId(authorId);
  };

  const handleBackClick = () => {
    setSelectedAuthorId(null);
  };

  // If an author is selected, show their profile
  if (selectedAuthorId) {
    return <AuthorProfile authorId={selectedAuthorId} onBackClick={handleBackClick} />;
  }

  return (
    <div className="author-name-search">
      <h2>Find Author by Name</h2>
      <div className="search-container">
        <form onSubmit={handleSearch} className="name-search-form">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Enter author name..."
            className="name-search-input"
            required
          />
          <button 
            type="submit" 
            className="search-button" 
            disabled={loading}
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </form>
      </div>

      {error && <div className="error-message">{error}</div>}

      {authors.length > 0 && (
        <div className="authors-list">
          <h3>Search Results</h3>
          <div className="author-results">
            {authors.map((author) => (
              <div 
                key={author.author_id}
                className="author-result-card"
                onClick={() => handleAuthorClick(author.author_id)}
              >
                <div className="author-result-name">{author.name}</div>
                <div className="author-result-publications">
                  Publications: {author.publication_count}
                </div>
                <button className="view-profile-button">View Profile</button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default AuthorNameSearch;
