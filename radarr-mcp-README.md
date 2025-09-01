# Radarr MCP Server

A Model Context Protocol (MCP) server for interacting with Radarr API. This server provides tools for searching movies in your library, searching for new movies, and adding movies to your library.

## Features

- **Search User Library**: Search for movies already in your Radarr library
- **Search New Movies**: Search for movies not in your library (external search via TMDb)
- **Add Movie to Library**: Add movies to your Radarr library with monitoring and automatic search

## Installation

1. **Install Dependencies**:
   ```bash
   pip install -r requirements-radarr-mcp.txt
   ```

2. **Configure Environment Variables**:

   **Option 1: Using .env file (Recommended)**:
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env with your values
   nano .env
   ```

   **Option 2: Using system environment variables**:
   ```bash
   export RADARR_URL="http://localhost:7878"
   export RADARR_API_KEY="your_api_key_here"
   ```

3. **Find Your Radarr API Key**:
   - Open Radarr web interface
   - Go to Settings → General → Security
   - Copy the API Key value

## Configuration

### Environment Variables

The script supports loading configuration from a `.env` file or system environment variables:

- `RADARR_URL`: Your Radarr server URL (default: http://localhost:7878)
- `RADARR_API_KEY`: Your Radarr API key (required)

### .env File Setup

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your actual values:
   ```
   RADARR_URL=http://localhost:7878
   RADARR_API_KEY=your_actual_api_key_here
   ```

The script will automatically load the `.env` file if present, falling back to system environment variables if not found.

### MCP Client Configuration

Add to your MCP client configuration:

```json
{
  "mcpServers": {
    "radarr": {
      "command": "python",
      "args": ["/path/to/radarr-mcp.py"],
      "env": {
        "RADARR_URL": "http://localhost:7878",
        "RADARR_API_KEY": "your_api_key_here"
      }
    }
  }
}
```

## Usage

### Search User Library

Search for movies already in your Radarr library:

```
Search for "matrix" movies in my library
```

**Parameters**:
- `query`: Search term (movie title, IMDb ID, or TMDb ID)

**Returns**: List of movies in your library matching the search term, including:
- Title and year
- Monitoring status
- File availability
- Quality profile
- TMDb and IMDb IDs

### Search New Movies

Search for movies not in your library (external search):

```
Search for "inception" movies to add
```

**Parameters**:
- `query`: Search term (movie title, IMDb ID, or TMDb ID)

**Returns**: List of movies available to add, including:
- Title, year, and overview
- IMDb rating
- TMDb and IMDb IDs

### Add Movie to Library

Add a movie to your Radarr library:

```
Add movie with TMDb ID 27205 titled "Inception" from 2010 to /movies folder
```

**Parameters**:
- `tmdb_id`: The Movie Database ID (required)
- `title`: Movie title (required)
- `year`: Release year (required)
- `root_folder_path`: Root folder for storing the movie (required)
- `quality_profile_id`: Quality profile ID (optional, default: 6 for HD-1080p)
- `monitored`: Monitor for releases (optional, default: true)
- `search_for_movie`: Search immediately after adding (optional, default: true)

## Quality Profiles

Common quality profile IDs:
- 1: SD
- 4: HD-720p  
- 6: HD-1080p
- 7: Ultra-HD

Use the Radarr web interface to see your specific quality profile IDs.

## Root Folders

You must specify a valid root folder path when adding movies. Check your Radarr Settings → Media Management → Root Folders to see available paths.

## Error Handling

The MCP server provides detailed error messages for:
- Connection issues
- Invalid API keys
- Missing root folders
- HTTP errors
- Invalid parameters

## Testing

Test the connection:

```bash
# Set environment variables
export RADARR_URL="http://localhost:7878"
export RADARR_API_KEY="your_api_key_here"

# Run the server
python radarr-mcp.py
```

The server will test the connection on startup and report any issues.

## Security Notes

- Keep your API key secure and don't share it
- Use HTTPS URLs when accessing Radarr over the network
- Validate that root folder paths are correct to avoid file system issues

## Troubleshooting

### Connection Issues
- Verify Radarr is running and accessible
- Check the URL format (include http:// or https://)
- Verify the API key is correct

### Permission Issues  
- Ensure the MCP server has network access to Radarr
- Check firewall settings if Radarr is on a different machine

### API Errors
- Check Radarr logs for detailed error information
- Verify movie data (TMDb IDs, root folder paths)
- Ensure quality profiles exist

## Development

The MCP server is built using:
- Python 3.10+
- MCP SDK for protocol handling
- httpx for HTTP requests
- asyncio for async operations

To extend functionality, add new tools to the `handle_list_tools()` method and corresponding handlers in `handle_call_tool()`.

## License

This MCP server is provided as-is for integration with Radarr systems.