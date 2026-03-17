// src/components/AuthorCard.js
import React from "react";

function AuthorCard({ author, onAuthorClick }) {
  const { author_id, name, publication_count, papers } = author;

  return (
    <div className="card author-card" onClick={() => onAuthorClick(author_id)}>
      <div className="author-header">
        <h3 className="author-name">{name}</h3>
        <p className="publication-count">
          <span role="img" aria-label="Publications">📚</span> {publication_count} publications
        </p>
        <button className="view-profile-btn">View Profile</button>
      </div>

      {papers && papers.length > 0 && (
        <div className="papers-list">
          <h4 className="papers-title">Relevant Papers:</h4>
          <ul>
            {papers.map((paper) => (
              <li key={paper.paper_id} className="paper-item">
                <span className="paper-title">
                  <span role="img" aria-label="Paper">📝</span> {paper.title}
                </span>
                {paper.year && <span className="paper-year"> ({paper.year})</span>}
                {paper.doi && (
                  <>
                    {" "}
                    |{" "}
                    <a
                      href={`https://doi.org/${paper.doi}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="doi-link"
                    >
                      DOI
                    </a>
                  </>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default AuthorCard;
