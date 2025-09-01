# Radarr API Details and Reference

## Overview

Radarr is a movie collection manager for Usenet and BitTorrent users. It monitors multiple RSS feeds for new movies and interfaces with clients and indexers to grab, sort, and rename them. The Radarr API provides comprehensive endpoints for managing your movie library programmatically.

## Authentication

### API Key Authentication
All API requests require authentication using one of two methods:

1. **Header Authentication** (Recommended):
   ```
   X-Api-Key: YOUR_API_KEY_HERE
   ```

2. **Query Parameter Authentication**:
   ```
   ?apikey=YOUR_API_KEY_HERE
   ```

### Finding Your API Key
1. Navigate to Radarr web interface
2. Go to Settings → General → Security
3. Copy the API Key value

## Base URL Structure

### API Versions
- **Radarr v0.2**: `http://your-server:port/api`
- **Radarr v3+**: `http://your-server:port/api/v3` (Recommended)

### Example Base URLs
- Local: `http://localhost:7878/api/v3`
- Remote: `http://192.168.1.100:7878/api/v3`

## Core Endpoints

### 1. Movie Library Management

#### Get All Movies
```
GET /api/v3/movie
```
**Response**: Array of all movies in your library

#### Get Specific Movie
```
GET /api/v3/movie/{id}
```
**Parameters**:
- `id`: Movie database ID

#### Search Movies in Library
```
GET /api/v3/movie?term={searchTerm}
```
**Parameters**:
- `term`: Search query (movie title, IMDb ID, TMDb ID)

### 2. Movie Search (External)

#### Search for New Movies
```
GET /api/v3/movie/lookup
```
**Parameters**:
- `term`: Search query (title, IMDb ID, TMDb ID)

**Example**:
```
GET /api/v3/movie/lookup?term=the+matrix
```

### 3. Adding Movies

#### Add Single Movie
```
POST /api/v3/movie
```

**Request Body**:
```json
{
  "title": "The Matrix",
  "year": 1999,
  "tmdbId": 603,
  "imdbId": "tt0133093",
  "path": "/movies/The Matrix (1999)",
  "qualityProfileId": 6,
  "monitored": true,
  "minimumAvailability": "announced",
  "addOptions": {
    "searchForMovie": true
  },
  "images": [
    {
      "coverType": "poster",
      "url": "https://image.tmdb.org/t/p/w1280/poster.jpg"
    }
  ]
}
```

#### Add Multiple Movies
```
POST /api/v3/movie/import
```

**Request Body**:
```json
[
  {
    "title": "Movie 1",
    "tmdbId": 123,
    "path": "/movies/Movie 1 (2023)",
    "qualityProfileId": 6,
    "monitored": true
  },
  {
    "title": "Movie 2", 
    "tmdbId": 456,
    "path": "/movies/Movie 2 (2023)",
    "qualityProfileId": 6,
    "monitored": true
  }
]
```

### 4. Movie Management

#### Update Movie
```
PUT /api/v3/movie/{id}
```

#### Delete Movie
```
DELETE /api/v3/movie/{id}
```
**Parameters**:
- `deleteFiles`: Boolean to delete movie files
- `addImportExclusion`: Boolean to exclude from future imports

### 5. Search Operations

#### Manual Movie Search
```
POST /api/v3/command
```

**Request Body**:
```json
{
  "name": "MoviesSearch",
  "movieIds": [1, 2, 3]
}
```

#### Missing Movies Search
```
POST /api/v3/command
```

**Request Body**:
```json
{
  "name": "MissingMoviesSearch"
}
```

## Quality Profiles

### Get Quality Profiles
```
GET /api/v3/qualityprofile
```

### Common Quality Profile IDs
- 1: SD
- 4: HD-720p
- 6: HD-1080p
- 7: Ultra-HD

## Root Folders

### Get Root Folders
```
GET /api/v3/rootfolder
```

**Response Example**:
```json
[
  {
    "id": 1,
    "path": "/movies",
    "accessible": true,
    "freeSpace": 500000000000,
    "unmappedFolders": []
  }
]
```

## System Information

### Get System Status
```
GET /api/v3/system/status
```

### Get Health Status
```
GET /api/v3/health
```

## Python API Client Examples

### Using arrapi Library
```python
from arrapi import RadarrAPI

# Initialize connection
radarr = RadarrAPI(
    url="http://localhost:7878", 
    apikey="your_api_key_here"
)

# Search for movies in library
movies = radarr.search_movies("The Matrix")

# Search for new movies (external)
search_results = radarr.lookup_movie("Inception")

# Add a movie
movie_data = {
    "tmdbId": 27205,
    "rootFolderPath": "/movies",
    "qualityProfileId": 6,
    "monitored": True,
    "searchForMovie": True
}
radarr.add_movie(movie_data)
```

### Direct HTTP Requests
```python
import requests

base_url = "http://localhost:7878/api/v3"
headers = {"X-Api-Key": "your_api_key_here"}

# Search library
response = requests.get(
    f"{base_url}/movie?term=matrix",
    headers=headers
)
movies = response.json()

# Add movie
movie_data = {
    "title": "The Matrix",
    "tmdbId": 603,
    "path": "/movies/The Matrix (1999)",
    "qualityProfileId": 6,
    "monitored": True,
    "addOptions": {"searchForMovie": True}
}

response = requests.post(
    f"{base_url}/movie",
    headers=headers,
    json=movie_data
)
```

## Key API Parameters

### Minimum Availability Options
- `"announced"`: When movie is announced
- `"inCinemas"`: When movie is in cinemas
- `"released"`: When movie is physically/digitally released

### Monitor Options
- `true`: Monitor for releases
- `false`: Don't monitor

### Search Options
- `searchForMovie`: Boolean to trigger immediate search after adding

## Error Handling

### Common HTTP Status Codes
- `200`: Success
- `201`: Created (successful add)
- `400`: Bad Request (invalid parameters)
- `401`: Unauthorized (invalid API key)
- `404`: Not Found
- `500`: Internal Server Error

### Error Response Format
```json
{
  "message": "Error description",
  "description": "Detailed error information"
}
```

## Rate Limiting

Radarr doesn't have built-in API rate limiting, but it's recommended to:
- Limit concurrent requests to 5-10
- Add delays between bulk operations
- Monitor system resources during heavy API usage

## Best Practices

1. **Always use API v3** for new implementations
2. **Use batch operations** when adding multiple movies
3. **Include error handling** for network timeouts and API errors
4. **Cache quality profiles and root folders** instead of fetching repeatedly
5. **Use TMDb IDs** when possible for more reliable movie identification
6. **Test with a small dataset** before bulk operations

## Integration Considerations

### For MCP Implementation
- Implement connection testing during initialization
- Cache frequently used data (quality profiles, root folders)
- Provide clear error messages for common issues
- Support both search and add operations
- Allow configuration of quality profiles and root folders
- Include proper input validation for movie data

This documentation provides the foundation for creating a comprehensive MCP integration with Radarr's API.