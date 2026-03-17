// src/components/UploadPaper.js
import React, { useState } from "react";
import "../App.css";

function UploadPaper() {
    const [selectedFile, setSelectedFile] = useState(null);
    const [paperUrl, setPaperUrl] = useState("");
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState(null);
    const [paperData, setPaperData] = useState(null);
    const [inputMethod, setInputMethod] = useState("file"); // "file" or "url"

    const handleFileChange = (e) => {
        setSelectedFile(e.target.files[0]);
        setPaperData(null);
        setError(null);
    };

    const handleUrlChange = (e) => {
        setPaperUrl(e.target.value);
        setPaperData(null);
        setError(null);
    };

    const handleMethodChange = (method) => {
        setInputMethod(method);
        setError(null);
        setPaperData(null);
    };

    const downloadAsJson = () => {
        if (!paperData) return;
        
        // Format the data to match the expected JSON format for JSON upload search
        const jsonData = {
            domains: Array.isArray(paperData.domain) 
                ? paperData.domain 
                : paperData.domain ? [paperData.domain] : [],
            data_collection_methods: paperData.data_collection_methods || [],
            data_analysis_methods: paperData.data_analysis_methods || []
        };
        
        // Create a Blob with the JSON data
        const blob = new Blob([JSON.stringify(jsonData, null, 2)], { type: 'application/json' });
        
        // Create a download link and trigger the download
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${paperData.title || 'paper'}_data.json`;
        document.body.appendChild(a);
        a.click();
        
        // Clean up
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);

        // Validate input based on selected method
        if (inputMethod === "file" && !selectedFile) {
            setError("Please select a PDF file.");
            return;
        }

        if (inputMethod === "url" && !paperUrl) {
            setError("Please enter a valid URL.");
            return;
        }

        // Remove the strict .pdf check
        // if (inputMethod === "url" && !paperUrl.toLowerCase().endsWith(".pdf")) {
        //    setError("URL must point to a PDF file.");
        //    return;
        // }

        setUploading(true);
        try {
            let response;
            
            if (inputMethod === "file") {
                // Handle file upload
                const formData = new FormData();
                formData.append("file", selectedFile);

                response = await fetch("http://localhost:8000/api/papers/upload-llm", {
                    method: "POST",
                    body: formData,
                });
            } else {
                // Handle URL submission
                response = await fetch("http://localhost:8000/api/papers/analyze-from-url", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({ url: paperUrl }),
                });
            }

            if (!response.ok) {
                throw new Error(`Request failed: ${response.statusText}`);
            }

            const data = await response.json();
            setPaperData(data);
        } catch (err) {
            console.error(err);
            setError("Upload or processing failed. Please try again.");
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="app-container">
            <div className="card" style={{ marginBottom: "2rem" }}>
                <h2 style={{ fontSize: "1.75rem", marginBottom: "1rem", color: "var(--color-primary)" }}>
                    Upload a Research Paper
                </h2>
                <p style={{ color: "var(--color-text-muted)", marginBottom: "1.5rem" }}>
                    Upload your PDF or provide a URL, and we'll automatically extract the domain, data collection, and analysis methods using AI.
                </p>

                <div style={{ display: "flex", gap: "1rem", marginBottom: "1.5rem" }}>
                    <button
                        type="button"
                        onClick={() => handleMethodChange("file")}
                        style={{
                            padding: "0.5rem 1rem",
                            background: inputMethod === "file" ? "var(--color-accent)" : "#f0f0f0",
                            color: inputMethod === "file" ? "#fff" : "#333",
                            border: "none",
                            borderRadius: "4px",
                            cursor: "pointer",
                            fontWeight: inputMethod === "file" ? "bold" : "normal"
                        }}
                    >
                        Upload PDF File
                    </button>
                    <button
                        type="button"
                        onClick={() => handleMethodChange("url")}
                        style={{
                            padding: "0.5rem 1rem",
                            background: inputMethod === "url" ? "var(--color-accent)" : "#f0f0f0",
                            color: inputMethod === "url" ? "#fff" : "#333",
                            border: "none",
                            borderRadius: "4px",
                            cursor: "pointer",
                            fontWeight: inputMethod === "url" ? "bold" : "normal"
                        }}
                    >
                        Provide PDF URL
                    </button>
                </div>

                <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                    {inputMethod === "file" ? (
                        <input
                            type="file"
                            accept="application/pdf"
                            onChange={handleFileChange}
                            style={{
                                padding: "0.5rem",
                                border: "1px solid var(--color-border)",
                                borderRadius: "4px",
                                background: "#fff",
                            }}
                        />
                    ) : (
                        <input
                            type="url"
                            value={paperUrl}
                            onChange={handleUrlChange}
                            placeholder="Enter PDF URL (https://example.com/paper.pdf)"
                            style={{
                                padding: "0.75rem",
                                border: "1px solid var(--color-border)",
                                borderRadius: "4px",
                                width: "100%",
                            }}
                        />
                    )}

                    <button
                        type="submit"
                        disabled={
                            (inputMethod === "file" && !selectedFile) || 
                            (inputMethod === "url" && !paperUrl) || 
                            uploading
                        }
                        style={{
                            backgroundColor: uploading ? "#ccc" : "var(--color-accent)",
                            color: "#fff",
                            padding: "0.75rem",
                            border: "none",
                            borderRadius: "4px",
                            cursor: uploading ? "not-allowed" : "pointer",
                        }}
                    >
                        {uploading ? "Processing..." : "Analyze Paper"}
                    </button>

                    {uploading && (
                        <div style={{ fontSize: "0.9rem", color: "var(--color-text-muted)" }}>
                            <span role="img" aria-label="Loading">⏳</span> Analyzing paper with LLM. This may take up to a minute...
                        </div>
                    )}

                    {error && (
                        <div style={{ color: "red", fontWeight: "bold" }}>
                            <span role="img" aria-label="Warning">⚠️</span> {error}
                        </div>
                    )}
                </form>
            </div>

            {paperData && (
                <div className="card">
                    <h3 style={{ fontSize: "1.5rem", color: "var(--color-primary)", marginBottom: "1rem" }}>
                        <span role="img" aria-label="Success">✅</span> Extracted Insights
                    </h3>
                    <div style={{ lineHeight: "1.75", fontSize: "1rem" }}>
                        <p><strong><span role="img" aria-label="Document">📄</span> Paper ID:</strong> {paperData.paper_id}</p>
                        <p><strong><span role="img" aria-label="Memo">📝</span> Paper Title:</strong> {paperData.title || "Untitled Paper"}</p>
                        <p><strong><span role="img" aria-label="Books">📚</span> Domain:</strong> {paperData.domain || "Not detected"}</p>
                        <p><strong><span role="img" aria-label="Memo">📝</span> Data Collection Methods:</strong> {paperData.data_collection_methods?.join(", ") || "None"}</p>
                        <p><strong><span role="img" aria-label="Chart">📊</span> Data Analysis Methods:</strong> {paperData.data_analysis_methods?.join(", ") || "None"}</p>
                        <p><strong><span role="img" aria-label="Person">👤</span> Authors:</strong> {paperData.authors?.join(", ") || "Not available"}</p>
                        
                        <div style={{ marginTop: "1.5rem" }}>
                            <button 
                                onClick={downloadAsJson}
                                className="download-json-button"
                            >
                                <span role="img" aria-label="Download">📥</span> Download as JSON
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default UploadPaper;
