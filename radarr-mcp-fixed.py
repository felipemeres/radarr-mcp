#!/usr/bin/env python3
"""
MCP Server for Radarr API
Provides tools for interacting with Radarr movie management
"""

import json
import sys
import os
import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("radarr-mcp")

class RadarrMCPServer:
    def __init__(self):
        self.radarr_url = None
        self.api_key = None
        self.http_client = None
        self.tools = {
            "search_user_library": {
                "name": "search_user_library",
                "description": "Search for movies in the user's Radarr library",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (movie title, IMDb ID, or TMDb ID)"
                        }
                    },
                    "required": ["query"]
                }
            },
            "search_new_movies": {
                "name": "search_new_movies", 
                "description": "Search for movies not in the library (external search)",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (movie title, IMDb ID, or TMDb ID)"
                        }
                    },
                    "required": ["query"]
                }
            },
            "add_movie_to_library": {
                "name": "add_movie_to_library",
                "description": "Add a movie to the Radarr library",
                "inputSchema": {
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
            }
        }

    async def initialize(self):
        """Initialize Radarr connection"""
        # Load environment variables from .env file
        try:
            script_dir = Path(__file__).parent
            env_file = script_dir / ".env"
            
            if env_file.exists():
                with open(env_file) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key.strip()] = value.strip()
                logger.info(f"Loaded environment variables from {env_file}")
        except Exception as e:
            logger.warning(f"Error loading .env file: {e}")

        self.radarr_url = os.getenv("RADARR_URL", "http://localhost:7878").rstrip('/')
        self.api_key = os.getenv("RADARR_API_KEY")
        
        if not self.api_key:
            raise ValueError("RADARR_API_KEY environment variable is required")

        # Create HTTP client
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
        try:
            response = await self.http_client.get(f"{self.radarr_url}/api/v3/system/status")
            response.raise_for_status()
            status = response.json()
            logger.info(f"Connected to Radarr {status.get('version', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to connect to Radarr: {e}")
            raise

    async def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming MCP requests"""
        method = request.get("method")
        
        if method == "tools/list":
            return {
                "jsonrpc": "2.0", 
                "id": request.get("id"),
                "result": {
                    "tools": list(self.tools.values())
                }
            }
        elif method == "tools/call":
            tool_name = request.get("params", {}).get("name")
            arguments = request.get("params", {}).get("arguments", {})
            
            try:
                result = await self.call_tool(tool_name, arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"), 
                    "result": result
                }
            except Exception as e:
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "error": {
                        "code": -32603,
                        "message": str(e)
                    }
                }
        else:
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            }

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tool calls"""
        if not self.http_client:
            await self.initialize()
            
        if name == "search_user_library":
            return await self.search_user_library(arguments["query"])
        elif name == "search_new_movies":
            return await self.search_new_movies(arguments["query"])
        elif name == "add_movie_to_library":
            return await self.add_movie_to_library(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")

    async def search_user_library(self, query: str) -> Dict[str, Any]:
        """Search movies in user library"""
        try:
            response = await self.http_client.get(
                f"{self.radarr_url}/api/v3/movie",
                params={"term": query} if query else {}
            )
            response.raise_for_status()
            movies = response.json()
            
            if not movies:
                text = f"No movies found in library matching '{query}'"
            else:
                lines = [f"Found {len(movies)} movie(s) in library matching '{query}':\n"]
                
                for movie in movies[:10]:
                    title = movie.get('title', 'Unknown')
                    year = movie.get('year', 'Unknown')
                    status = movie.get('status', 'Unknown')
                    monitored = "Monitored" if movie.get('monitored', False) else "Not Monitored"
                    has_file = "Available" if movie.get('hasFile', False) else "Missing"
                    
                    lines.append(
                        f"• **{title} ({year})**\n"
                        f"  - Status: {status} | {monitored} | {has_file}\n"
                        f"  - TMDb ID: {movie.get('tmdbId', 'N/A')}\n"
                    )
                
                if len(movies) > 10:
                    lines.append(f"\n... and {len(movies) - 10} more movies")
                
                text = "\n".join(lines)
            
            return {
                "content": [
                    {
                        "type": "text",
                        "text": text
                    }
                ]
            }
            
        except Exception as e:
            return {
                "content": [
                    {
                        "type": "text", 
                        "text": f"Error searching library: {str(e)}"
                    }
                ]
            }

    async def search_new_movies(self, query: str) -> Dict[str, Any]:
        """Search for new movies external to library"""
        try:
            response = await self.http_client.get(
                f"{self.radarr_url}/api/v3/movie/lookup",
                params={"term": query}
            )
            response.raise_for_status()
            movies = response.json()
            
            if not movies:
                text = f"No movies found for '{query}'"
            else:
                lines = [f"Found {len(movies)} movie(s) for '{query}':\n"]
                
                for movie in movies[:10]:
                    title = movie.get('title', 'Unknown')
                    year = movie.get('year', 'Unknown')
                    overview = movie.get('overview', 'No overview available')[:200]
                    if len(movie.get('overview', '')) > 200:
                        overview += '...'
                    
                    tmdb_id = movie.get('tmdbId', 'N/A')
                    rating = movie.get('ratings', {}).get('imdb', {}).get('value', 'N/A')
                    
                    lines.append(
                        f"• **{title} ({year})**\n"
                        f"  - Rating: {rating}/10\n"
                        f"  - Overview: {overview}\n"
                        f"  - TMDb ID: {tmdb_id}\n"
                    )
                
                if len(movies) > 10:
                    lines.append(f"\n... and {len(movies) - 10} more movies")
                
                lines.append(f"\n**Note**: Use 'add_movie_to_library' tool with TMDb ID to add any of these movies.")
                text = "\n".join(lines)
            
            return {
                "content": [
                    {
                        "type": "text",
                        "text": text
                    }
                ]
            }
            
        except Exception as e:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Error searching for movies: {str(e)}"
                    }
                ]
            }

    async def add_movie_to_library(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Add movie to library"""
        try:
            # Get root folders
            root_response = await self.http_client.get(f"{self.radarr_url}/api/v3/rootfolder")
            root_response.raise_for_status()
            root_folders = root_response.json()
            
            root_folder_path = args["root_folder_path"]
            matching_root = next((rf for rf in root_folders if rf["path"] == root_folder_path), None)
            
            if not matching_root:
                available_paths = [rf["path"] for rf in root_folders]
                text = f"Root folder '{root_folder_path}' not found. Available: {', '.join(available_paths)}"
            else:
                # Add movie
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
                
                response = await self.http_client.post(
                    f"{self.radarr_url}/api/v3/movie",
                    json=movie_data
                )
                response.raise_for_status()
                
                search_status = "Search initiated" if args.get("search_for_movie", True) else "No search initiated"
                monitor_status = "Monitored" if args.get("monitored", True) else "Not monitored"
                
                text = (f"✅ Successfully added **{args['title']} ({args['year']})** to library\n"
                       f"- TMDb ID: {args['tmdb_id']}\n"
                       f"- Quality Profile ID: {args.get('quality_profile_id', 6)}\n"
                       f"- Root Folder: {root_folder_path}\n"
                       f"- Status: {monitor_status}\n" 
                       f"- Search: {search_status}")
                
            return {
                "content": [
                    {
                        "type": "text",
                        "text": text
                    }
                ]
            }
            
        except Exception as e:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"❌ Error adding movie: {str(e)}"
                    }
                ]
            }

async def main():
    """Main entry point"""
    server = RadarrMCPServer()
    
    try:
        # Initialize connection
        await server.initialize()
        logger.info("Radarr MCP Server initialized successfully")
    except Exception as e:
        print(f"Error: Failed to initialize Radarr connection: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Handle requests
    for line in sys.stdin:
        try:
            request = json.loads(line.strip())
            response = await server.handle_request(request)
            print(json.dumps(response))
            sys.stdout.flush()
        except json.JSONDecodeError:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": "Parse error"
                }
            }
            print(json.dumps(error_response))
            sys.stdout.flush()
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0", 
                "id": None,
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }
            print(json.dumps(error_response))
            sys.stdout.flush()

if __name__ == "__main__":
    asyncio.run(main())