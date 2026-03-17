// src/App.js
import React from "react";
import FilterPanel from "./components/FilterPanel";
import ResultsDisplay from "./components/ResultsDisplay";
import UploadPaper from "./components/UploadPaper"; // your PDF upload component
import AuthorNameSearch from "./components/AuthorNameSearch"; // new author name search component
import JsonUploadSearch from "./components/JsonUploadSearch"; // JSON upload search component
import "./App.css";

function App() {
  const [filters, setFilters] = React.useState({
    keyword: "",
    minPublications: "",
    topAuthors: "",
    startYear: "",
  });

  // Entire search result from the backend
  const [results, setResults] = React.useState(null);
  // Toggle for the PDF upload form and author name search
  const [showUploadPanel, setShowUploadPanel] = React.useState(false);
  const [showAuthorNameSearch, setShowAuthorNameSearch] = React.useState(false);
  const [showJsonUploadSearch, setShowJsonUploadSearch] = React.useState(false);

  return (
    <div className="app-container">
      {/* Navbar */}
      <nav className="navbar">
        <a href="/" className="navbar-brand">
          FindReviewer
        </a>
        <div className="nav-buttons">
          <button 
            className="nav-btn"
            onClick={() => {
              setShowUploadPanel(false);
              setShowAuthorNameSearch(!showAuthorNameSearch);
            }}
          >
            {showAuthorNameSearch ? "Back to Search" : "Find Author by Name"}
          </button>          <button 
            className="nav-btn"
            onClick={() => {
              setShowAuthorNameSearch(false);
              setShowJsonUploadSearch(false);
              setShowUploadPanel(!showUploadPanel);
            }}
          >
            {showUploadPanel ? "Hide Upload" : "Upload PDF"}
          </button>
          <button 
            className="nav-btn"
            onClick={() => {
              setShowAuthorNameSearch(false);
              setShowUploadPanel(false);
              setShowJsonUploadSearch(!showJsonUploadSearch);
            }}
          >
            {showJsonUploadSearch ? "Hide JSON Search" : "Upload JSON"}
          </button>
        </div>
      </nav>      <div className="main-content">
        {showUploadPanel ? (
          // If toggled, show the PDF upload form in the main area
          <UploadPaper />
        ) : showAuthorNameSearch ? (
          // If author name search is toggled, show that component
          <AuthorNameSearch />
        ) : showJsonUploadSearch ? (
          // If JSON upload search is toggled, show that component
          <JsonUploadSearch />
        ) : (
          // Otherwise, show the FilterPanel on the left & Results on the right
          <>
            <div className="filter-panel">
              <FilterPanel
                filters={filters}
                setFilters={setFilters}
                setResults={setResults}
              />
            </div>
            <div className="results-display">
              <ResultsDisplay
                results={results}
                keyword={filters.keyword}
              />
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default App;
