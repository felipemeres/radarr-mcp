#!/usr/bin/env python3
"""
Radarr MCP Server

A Model Context Protocol server for interacting with Radarr API.
Provides tools for searching movies in library, searching for new movies, and adding movies to library.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional
import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("radarr-mcp")

class RadarrMCP:
    """Radarr MCP Server implementation"""
    
    def __init__(self):
        self.app = Server("radarr-mcp")
        self.radarr_url: Optional[str] = None
        self.api_key: Optional[str] = None
        self.http_client: Optional[httpx.AsyncClient] = None
        
        # Register handlers
        self.app.list_tools()(self.handle_list_tools)
        self.app.call_tool()(self.handle_call_tool)
        
    async def initialize(self, radarr_url: str, api_key: str):
        """Initialize connection to Radarr"""
        self.radarr_url = radarr_url.rstrip('/')
        self.api_key = api_key
        
        # Create HTTP client with authentication headers
        headers = {
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }
        
        self.http_client = httpx.AsyncClient(
            headers=headers,
            timeout=30.0,
            follow_redirects=True
        )
        
        # Test connection
        await self._test_connection()
        logger.info(f"Successfully connected to Radarr at {self.radarr_url}")
    
    async def _test_connection(self) -> bool:
        """Test connection to Radarr API"""
        if not self.http_client:
            raise ValueError("HTTP client not initialized")
            
        try:
            response = await self.http_client.get(f"{self.radarr_url}/api/v3/system/status")
            response.raise_for_status()
            status = response.json()
            logger.info(f"Connected to Radarr {status.get('version', 'unknown')}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Radarr: {e}")
            raise
    
    async def handle_list_tools(self) -> List[Tool]:
        """List available tools"""
        return [
            Tool(
                name="search_user_library",
                description="Search for movies in the user's Radarr library",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (movie title, IMDb ID, or TMDb ID)"
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="search_new_movies",
                description="Search for movies not in the library (external search)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (movie title, IMDb ID, or TMDb ID)"
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="add_movie_to_library",
                description="Add a movie to the Radarr library",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "tmdb_id": {
                            "type": "integer",
                            "description": "The Movie Database (TMDb) ID"
                        },
                        "title": {
                            "type": "string",
                            "description": "Movie title"
                        },
                        "year": {
                            "type": "integer",
                            "description": "Movie release year"
                        },
                        "quality_profile_id": {
                            "type": "integer",
                            "description": "Quality profile ID (defaults to 6 for HD-1080p)",
                            "default": 6
                        },
                        "root_folder_path": {
                            "type": "string",
                            "description": "Root folder path for storing the movie"
                        },
                        "monitored": {
                            "type": "boolean",
                            "description": "Whether to monitor the movie for releases",
                            "default": True
                        },
                        "search_for_movie": {
                            "type": "boolean",
                            "description": "Whether to search for the movie immediately after adding",
                            "default": True
                        }
                    },
                    "required": ["tmdb_id", "title", "year", "root_folder_path"]
                }
            )
        ]
    
    async def handle_call_tool(self, name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle tool calls"""
        if not self.http_client:
            return [TextContent(
                type="text",
                text="Error: Radarr connection not initialized. Please provide radarr_url and api_key."
            )]
        
        try:
            if name == "search_user_library":
                return await self._search_user_library(arguments["query"])
            elif name == "search_new_movies":
                return await self._search_new_movies(arguments["query"])
            elif name == "add_movie_to_library":
                return await self._add_movie_to_library(arguments)
            else:
                return [TextContent(
                    type="text",
                    text=f"Unknown tool: {name}"
                )]
        except Exception as e:
            logger.error(f"Error in {name}: {e}")
            return [TextContent(
                type="text",
                text=f"Error executing {name}: {str(e)}"
            )]
    
    async def _search_user_library(self, query: str) -> List[TextContent]:
        """Search for movies in the user's library"""
        try:
            # Search movies in library
            response = await self.http_client.get(
                f"{self.radarr_url}/api/v3/movie",
                params={"term": query} if query else {}
            )
            response.raise_for_status()
            movies = response.json()
            
            if not movies:
                return [TextContent(
                    type="text",
                    text=f"No movies found in library matching '{query}'"
                )]
            
            # Format results
            result_lines = [f"Found {len(movies)} movie(s) in library matching '{query}':\\n"]
            
            for movie in movies[:10]:  # Limit to first 10 results
                title = movie.get('title', 'Unknown')
                year = movie.get('year', 'Unknown')
                status = movie.get('status', 'Unknown')
                monitored = "Monitored" if movie.get('monitored', False) else "Not Monitored"
                has_file = "Available" if movie.get('hasFile', False) else "Missing"
                quality_profile = movie.get('qualityProfileId', 'Unknown')
                
                result_lines.append(
                    f"• **{title} ({year})**\\n"
                    f"  - Status: {status}\\n"
                    f"  - {monitored} | {has_file}\\n"
                    f"  - Quality Profile: {quality_profile}\\n"
                    f"  - TMDb ID: {movie.get('tmdbId', 'N/A')}\\n"
                    f"  - IMDb ID: {movie.get('imdbId', 'N/A')}\\n"
                )
            
            if len(movies) > 10:
                result_lines.append(f"\\n... and {len(movies) - 10} more movies")
            
            return [TextContent(
                type="text",
                text="\\n".join(result_lines)
            )]
            
        except httpx.HTTPStatusError as e:
            return [TextContent(
                type="text",
                text=f"HTTP error searching library: {e.response.status_code} - {e.response.text}"
            )]
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error searching library: {str(e)}"
            )]
    
    async def _search_new_movies(self, query: str) -> List[TextContent]:
        """Search for movies not in the library (external search)"""
        try:
            # Search for movies using lookup endpoint
            response = await self.http_client.get(
                f"{self.radarr_url}/api/v3/movie/lookup",
                params={"term": query}
            )
            response.raise_for_status()
            movies = response.json()
            
            if not movies:
                return [TextContent(
                    type="text",
                    text=f"No movies found for '{query}'"
                )]
            
            # Format results
            result_lines = [f"Found {len(movies)} movie(s) for '{query}':\\n"]
            
            for movie in movies[:10]:  # Limit to first 10 results
                title = movie.get('title', 'Unknown')
                year = movie.get('year', 'Unknown')
                overview = movie.get('overview', 'No overview available')[:200]
                if len(movie.get('overview', '')) > 200:
                    overview += '...'
                
                tmdb_id = movie.get('tmdbId', 'N/A')
                imdb_id = movie.get('imdbId', 'N/A')
                rating = movie.get('ratings', {}).get('imdb', {}).get('value', 'N/A')
                
                result_lines.append(
                    f"• **{title} ({year})**\\n"
                    f"  - Rating: {rating}/10\\n"
                    f"  - Overview: {overview}\\n"
                    f"  - TMDb ID: {tmdb_id}\\n"
                    f"  - IMDb ID: {imdb_id}\\n"
                )
            
            if len(movies) > 10:
                result_lines.append(f"\\n... and {len(movies) - 10} more movies")
            
            result_lines.append(f"\\n**Note**: Use 'add_movie_to_library' tool with TMDb ID to add any of these movies.")
            
            return [TextContent(
                type="text",
                text="\\n".join(result_lines)
            )]
            
        except httpx.HTTPStatusError as e:
            return [TextContent(
                type="text",
                text=f"HTTP error searching for movies: {e.response.status_code} - {e.response.text}"
            )]
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error searching for movies: {str(e)}"
            )]
    
    async def _add_movie_to_library(self, args: Dict[str, Any]) -> List[TextContent]:
        """Add a movie to the library"""
        try:
            # Get root folders to validate path
            root_response = await self.http_client.get(f"{self.radarr_url}/api/v3/rootfolder")
            root_response.raise_for_status()
            root_folders = root_response.json()
            
            # Find matching root folder
            root_folder_path = args["root_folder_path"]
            matching_root = next((rf for rf in root_folders if rf["path"] == root_folder_path), None)
            
            if not matching_root:
                available_paths = [rf["path"] for rf in root_folders]
                return [TextContent(
                    type="text",
                    text=f"Root folder '{root_folder_path}' not found. Available root folders: {', '.join(available_paths)}"
                )]
            
            # Prepare movie data
            movie_data = {
                "title": args["title"],
                "year": args["year"],
                "tmdbId": args["tmdb_id"],
                "qualityProfileId": args.get("quality_profile_id", 6),
                "monitored": args.get("monitored", True),
                "minimumAvailability": "announced",
                "rootFolderPath": root_folder_path,
                "addOptions": {
                    "searchForMovie": args.get("search_for_movie", True)
                }
            }
            
            # Add the movie
            response = await self.http_client.post(
                f"{self.radarr_url}/api/v3/movie",
                json=movie_data
            )
            response.raise_for_status()
            added_movie = response.json()
            
            search_status = "Search initiated" if args.get("search_for_movie", True) else "No search initiated"
            monitor_status = "Monitored" if args.get("monitored", True) else "Not monitored"
            
            return [TextContent(
                type="text",
                text=f"✅ Successfully added **{args['title']} ({args['year']})** to library\\n"
                     f"- TMDb ID: {args['tmdb_id']}\\n"
                     f"- Quality Profile ID: {args.get('quality_profile_id', 6)}\\n"
                     f"- Root Folder: {root_folder_path}\\n"
                     f"- Status: {monitor_status}\\n"
                     f"- Search: {search_status}"
            )]
            
        except httpx.HTTPStatusError as e:
            error_detail = ""
            try:
                error_data = e.response.json()
                if isinstance(error_data, list) and error_data:
                    error_detail = f" - {error_data[0].get('errorMessage', '')}"
                elif isinstance(error_data, dict):
                    error_detail = f" - {error_data.get('errorMessage', '')}"
            except:
                pass
                
            return [TextContent(
                type="text",
                text=f"❌ HTTP error adding movie: {e.response.status_code}{error_detail}"
            )]
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error adding movie: {str(e)}"
            )]

# Global MCP instance
mcp_server = RadarrMCP()

async def main():
    """Main entry point"""
    import sys
    import os
    from pathlib import Path
    
    # Load environment variables from .env file
    try:
        from dotenv import load_dotenv
        
        # Look for .env file in the same directory as the script
        script_dir = Path(__file__).parent
        env_file = script_dir / ".env"
        
        if env_file.exists():
            load_dotenv(env_file)
            logger.info(f"Loaded environment variables from {env_file}")
        else:
            logger.info("No .env file found, using system environment variables")
            
    except ImportError:
        logger.warning("python-dotenv not installed, using system environment variables only")
    
    # Initialize from environment variables
    radarr_url = os.getenv("RADARR_URL", "http://localhost:7878")
    api_key = os.getenv("RADARR_API_KEY")
    
    if not api_key:
        print("Error: RADARR_API_KEY environment variable is required", file=sys.stderr)
        print("Usage: RADARR_URL=http://localhost:7878 RADARR_API_KEY=your_key python radarr-mcp.py", file=sys.stderr)
        sys.exit(1)
    
    try:
        await mcp_server.initialize(radarr_url, api_key)
    except Exception as e:
        print(f"Error: Failed to initialize Radarr connection: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Run the server using stdio transport
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await mcp_server.app.run(
            read_stream, 
            write_stream, 
            InitializationOptions(
                server_name="radarr-mcp",
                server_version="1.0.0",
                capabilities=mcp_server.app.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())