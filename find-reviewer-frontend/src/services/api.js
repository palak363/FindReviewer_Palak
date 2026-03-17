// src/services/api.js
import axios from "axios";

const BASE_URL = "http://127.0.0.1:8000"; // Adjust if your FastAPI server runs elsewhere

/**
 * fetchSearchResults
 * Calls the original title-based search endpoint:
 *   GET /api/authors/search?keyword=...&min_publications=...&top_n=...
 */
export const fetchSearchResults = async (filters) => {
  try {
    const { keyword, minPublications, topAuthors } = filters;

    const params = {
      keyword: keyword || '',
      min_publications: minPublications || 1,
      top_n: topAuthors || 10,
    };

    const response = await axios.get(`${BASE_URL}/api/authors/search`, { params });
    return response.data; // { top_authors: [...] } or your existing format
  } catch (error) {
    console.error("Error fetching search results:", error);
    throw error;
  }
};

/**
 * fetchSemanticSearchResults
 * Calls the semantic search endpoint:
 *   GET /api/authors/semantic-search?query=...&min_publications=...&top_n=...&start_year=...
 */
export const fetchSemanticSearchResults = async (filters) => {
  try {
    const { query, minPublications, topN, startYear } = filters;

    const params = {
      query: query || '',
      min_publications: minPublications || 1,
      top_n: topN || 10,
    };

    if (startYear) {
      params.start_year = startYear;
    }

    const response = await axios.get(`${BASE_URL}/api/authors/semantic-search`, {
      params,
    });
    return response.data; // { top_authors: [...] }
  } catch (error) {
    console.error("Error fetching semantic search results:", error);
    throw error;
  }
};

/**
 * fetchAuthorProfile
 * Calls the author profile endpoint:
 *   GET /api/authors/profile/{author_id}
 */
export const fetchAuthorProfile = async (authorId) => {
  try {
    const response = await axios.get(`${BASE_URL}/api/authors/profile/${authorId}`);
    return response.data;
  } catch (error) {
    console.error("Error fetching author profile:", error);
    throw error;
  }
};

/**
 * searchAuthorsByName
 * Calls the search by name endpoint:
 *   GET /api/authors/search-by-name?name=...&limit=...
 */
export const searchAuthorsByName = async (name, limit = 10) => {
  try {
    const params = {
      name,
      limit
    };

    const response = await axios.get(`${BASE_URL}/api/authors/search-by-name`, {
      params,
    });
    return response.data; // { authors: [...] }
  } catch (error) {
    console.error("Error searching authors by name:", error);
    throw error;
  }
};

