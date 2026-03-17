// src/components/ResultsDisplay.js
import React, { useState } from "react";
import AuthorCard from "./AuthorCard";
import AuthorProfile from "./AuthorProfile";

/**
 * Displays the search results object from the backend,
 * which typically includes { top_authors: [...] }.
 * Now includes functionality to view author profiles.
 */
function ResultsDisplay({ results, keyword }) {
  const [selectedAuthorId, setSelectedAuthorId] = useState(null);

  // Handler for when an author card is clicked
  const handleAuthorClick = (authorId) => {
    setSelectedAuthorId(authorId);
  };

  // Handler to go back from author profile to search results
  const handleBackToSearch = () => {
    setSelectedAuthorId(null);
  };

  // If an author profile is selected, show the author profile instead of results
  if (selectedAuthorId) {
    return <AuthorProfile authorId={selectedAuthorId} onBackClick={handleBackToSearch} />;
  }

  if (!results) {
    return (
      <div className="results-display">
        <div className="card">
          <p>No search performed yet.</p>
        </div>
      </div>
    );
  }

  const { top_authors } = results;

  if (!top_authors || top_authors.length === 0) {
    return (
      <div className="results-display">
        <div className="card">
          <p>No authors found for the given criteria.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="results-display">
      <p className="results-summary">Found {top_authors.length} authors{keyword ? ` matching "${keyword}"` : ""}</p>
      
      {top_authors.map((author) => (
        <AuthorCard 
          key={author.author_id} 
          author={author} 
          onAuthorClick={handleAuthorClick}
        />
      ))}
    </div>
  );
}

export default ResultsDisplay;
