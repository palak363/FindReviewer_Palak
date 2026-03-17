// src/components/AuthorProfile.js
import React, { useState, useEffect } from "react";
import { fetchAuthorProfile } from "../services/api";

/**
 * Component for displaying detailed author profile including:
 * - Author information
 * - Expertise in domains (subject areas)
 * - Expertise in research methods
 * - Publication history
 */
function AuthorProfile({ authorId, onBackClick }) {
  const [author, setAuthor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Get the expertise level badge color based on level
  const getExpertiseBadgeColor = (level) => {
    switch (level) {
      case "Expert":
        return "#2e7d32"; // Dark green
      case "Intermediate":
        return "#1976d2"; // Blue
      case "Novice":
        return "#ed6c02"; // Orange
      default:
        return "#757575"; // Grey
    }
  };

  useEffect(() => {
    async function loadAuthorProfile() {
      try {
        setLoading(true);
        const data = await fetchAuthorProfile(authorId);
        setAuthor(data);
      } catch (err) {
        console.error("Failed to load author profile:", err);
        setError("Failed to load author profile. Please try again.");
      } finally {
        setLoading(false);
      }
    }

    if (authorId) {
      loadAuthorProfile();
    }
  }, [authorId]);

  if (loading) {
    return (
      <div className="loading-container">
        <p>Loading author profile...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <p>{error}</p>
        <button onClick={onBackClick}>Back to Search</button>
      </div>
    );
  }

  if (!author) {
    return (
      <div className="error-container">
        <p>Author not found</p>
        <button onClick={onBackClick}>Back to Search</button>
      </div>
    );
  }

  return (
    <div className="author-profile">
      <div className="profile-header">
        <button className="back-button" onClick={onBackClick}>
          &larr; Back to Search
        </button>
        <h1>{author.name}</h1>
        <p className="publication-count">
          {author.publication_count} publications
        </p>
      </div>

      <div className="expertise-section">
        <h2>Subject Expertise</h2>
        <div className="expertise-container">
          {author.domain_expertise && author.domain_expertise.length > 0 ? (
            <div className="expertise-grid">
              {author.domain_expertise.map((domain, index) => {
                // Handle each domain separately
                const domainNames = domain.domain.includes(',') 
                  ? domain.domain.split(',').map(d => d.trim())
                  : [domain.domain];
                
                return domainNames.map((domainName, subIndex) => (
                  <div className="expertise-card" key={`${index}-${subIndex}`}>
                    <div 
                      className="expertise-level" 
                      style={{
                        backgroundColor: getExpertiseBadgeColor(domain.level)
                      }}
                    >
                      {domain.level}
                    </div>
                    <h3>{domainName}</h3>
                    <p>{domain.paper_count} papers</p>
                  </div>
                ));
              })}
            </div>
          ) : (
            <p>No domain expertise information available</p>
          )}
        </div>
      </div>

      <div className="expertise-section">
        <h2>Research Method Expertise</h2>
        <div className="expertise-container">
          {author.research_method_expertise && 
           author.research_method_expertise.length > 0 ? (
            <div className="expertise-grid">
              {author.research_method_expertise.map((method, index) => (
                <div className="expertise-card" key={index}>
                  <div 
                    className="expertise-level" 
                    style={{
                      backgroundColor: getExpertiseBadgeColor(method.level)
                    }}
                  >
                    {method.level}
                  </div>
                  <h3>{method.method}</h3>
                  <p>{method.paper_count} papers</p>
                </div>
              ))}
            </div>
          ) : (
            <p>No research method expertise information available</p>
          )}
        </div>
      </div>

      <div className="publications-section">
        <h2>Publications</h2>
        {author.papers && author.papers.length > 0 ? (
          <ul className="publications-list">
            {/* Remove duplicates by comparing titles */}
            {Array.from(new Map(author.papers.map(paper => [paper.title.toLowerCase(), paper])).values()).map((paper) => (
              <li key={paper.paper_id} className="paper-item">
                <div className="paper-title">{paper.title}</div>
                <div className="paper-meta">
                  {paper.year && <span className="paper-year">{paper.year}</span>}
                  {paper.doi && (
                    <a
                      href={`https://doi.org/${paper.doi}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="paper-doi"
                    >
                      <span role="img" aria-label="DOI link">📎</span> DOI: {paper.doi}
                    </a>
                  )}
                  {paper.url && (
                    <a
                      href={paper.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="paper-url"
                    >
                      <span role="img" aria-label="URL link">🔗</span> URL
                    </a>
                  )}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p>No publications found</p>
        )}
      </div>
    </div>
  );
}

export default AuthorProfile;
