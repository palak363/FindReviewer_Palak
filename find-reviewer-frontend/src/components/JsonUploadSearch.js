// src/components/JsonUploadSearch.js
import React, { useState } from 'react';
import axios from 'axios';

function JsonUploadSearch() {
    const [selectedFile, setSelectedFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState(null);
    const [searchResults, setSearchResults] = useState(null);
    const [jsonPreview, setJsonPreview] = useState(null);

    const handleFileChange = (e) => {
        const file = e.target.files[0];
        setSelectedFile(file);
        setError(null);
        setSearchResults(null);

        // Show a preview of the JSON file
        if (file) {
            const reader = new FileReader();
            reader.onload = (event) => {
                try {
                    const json = JSON.parse(event.target.result);
                    setJsonPreview(json);
                } catch (err) {
                    setJsonPreview(null);
                    setError("Invalid JSON file. Please check the file format.");
                }
            };
            reader.readAsText(file);
        } else {
            setJsonPreview(null);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!selectedFile) {
            setError("Please select a JSON file.");
            return;
        }

        setUploading(true);
        setError(null);

        try {
            const formData = new FormData();
            formData.append("file", selectedFile);

            const response = await axios.post(
                "http://localhost:8000/api/papers/json-search",
                formData,
                {
                    headers: {
                        "Content-Type": "multipart/form-data",
                    },
                }
            );

            setSearchResults(response.data);
            if (response.data.length === 0) {
                setError("No matching papers found. Try adjusting your search criteria.");
            }
        } catch (err) {
            console.error("Upload error:", err);
            if (err.response && err.response.data && err.response.data.detail) {
                setError(err.response.data.detail);
            } else {
                setError("Error searching for papers. Please try again.");
            }
        } finally {
            setUploading(false);
        }
    };

    const renderFormatHelp = () => (
        <div className="format-help">
            <h4>Expected JSON Format:</h4>
            <pre>{`{
  "domains": ["Domain1", "Domain2", ...],
  "data_collection_methods": ["Method1", "Method2", ...],
  "data_analysis_methods": ["Method1", "Method2", ...]
}`}</pre>
            <p>At least one of the fields must be provided.</p>
        </div>
    );

    const renderJsonPreview = () => {
        if (!jsonPreview) return null;

        const domains = jsonPreview.domains || [];
        const dataCollectionMethods = jsonPreview.data_collection_methods || [];
        const dataAnalysisMethods = jsonPreview.data_analysis_methods || [];

        return (
            <div className="json-preview card">
                <h4>File Preview:</h4>
                {domains.length > 0 && (
                    <div>
                        <strong>Domains:</strong> {domains.join(", ")}
                    </div>
                )}
                {dataCollectionMethods.length > 0 && (
                    <div>
                        <strong>Data Collection Methods:</strong> {dataCollectionMethods.join(", ")}
                    </div>
                )}
                {dataAnalysisMethods.length > 0 && (
                    <div>
                        <strong>Data Analysis Methods:</strong> {dataAnalysisMethods.join(", ")}
                    </div>
                )}
            </div>
        );
    };

    const renderSearchResults = () => {
        if (!searchResults) return null;

        return (
            <div className="search-results">
                <h3>Search Results ({searchResults.length} papers found)</h3>
                {searchResults.map((paper) => (
                    <div key={paper.paper_id} className="paper-card card">
                        <h4 className="paper-title">{paper.title}</h4>
                        <div className="paper-meta">
                            <p>
                                <strong>Authors:</strong>{" "}
                                {paper.authors.map((author) => author.name).join(", ")}
                            </p>
                            <p>
                                <strong>Similarity Score:</strong>{" "}
                                {(paper.similarity_score * 100).toFixed(1)}%
                            </p>
                            <p>
                                <strong>Domains:</strong> {paper.domains.join(", ")}
                            </p>
                            <p>
                                <strong>Research Methods:</strong>{" "}
                                {paper.research_methods.join(", ")}
                            </p>
                            {paper.year && <p><strong>Year:</strong> {paper.year}</p>}
                            {paper.doi && (
                                <p>
                                    <strong>DOI:</strong>{" "}
                                    <a
                                        href={`https://doi.org/${paper.doi}`}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                    >
                                        {paper.doi}
                                    </a>
                                </p>
                            )}
                            {paper.url && (
                                <p>
                                    <strong>URL:</strong>{" "}
                                    <a
                                        href={paper.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                    >
                                        Paper Link
                                    </a>
                                </p>
                            )}
                        </div>
                    </div>
                ))}
            </div>
        );
    };

    return (
        <div className="json-upload-search">
            <div className="card">
                <h2>Find Similar Papers by JSON Upload</h2>
                <p>
                    Upload a JSON file containing domains and research methods to find papers
                    with similar attributes.
                </p>

                {renderFormatHelp()}

                <form onSubmit={handleSubmit}>
                    <div className="file-input-container">
                        <input
                            type="file"
                            accept=".json"
                            onChange={handleFileChange}
                            className="file-input"
                        />
                    </div>

                    {renderJsonPreview()}

                    <button
                        type="submit"
                        disabled={uploading || !selectedFile}
                        className="submit-button"
                    >
                        {uploading ? "Searching..." : "Search"}
                    </button>

                    {error && <div className="error-message">{error}</div>}
                </form>
            </div>

            {renderSearchResults()}
        </div>
    );
}

export default JsonUploadSearch;
