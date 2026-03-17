// src/components/AuthorsList.js
import React from "react";
import AuthorCard from "./AuthorCard";

/**
 * Renders a list of authors using <AuthorCard />.
 * If there are no authors, displays a message prompting the user to adjust filters.
 */
function AuthorsList({ authors }) {
  if (!authors || authors.length === 0) {
    return (
      <div className="authors-list">
        <p>No authors found. Try adjusting your filters.</p>
      </div>
    );
  }

  return (
    <div className="authors-list">
      {authors.map((author) => (
        <AuthorCard key={author.author_id} author={author} />
      ))}
    </div>
  );
}

export default AuthorsList;
