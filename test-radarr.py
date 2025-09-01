#!/usr/bin/env python3
"""
Simple Radarr API test script
"""

import asyncio
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv

async def test_radarr_connection():
    """Test connection to Radarr and search for movies"""
    
    # Load environment variables from .env file
    script_dir = Path(__file__).parent
    env_file = script_dir / ".env"
    
    if env_file.exists():
        load_dotenv(env_file)
        print(f"Loaded environment variables from {env_file}")
    else:
        print("No .env file found, using system environment variables")
    
    # Get configuration
    radarr_url = os.getenv("RADARR_URL", "http://localhost:7878")
    api_key = os.getenv("RADARR_API_KEY")
    
    if not api_key:
        print("Error: RADARR_API_KEY environment variable is required")
        return
    
    print(f"Connecting to Radarr at {radarr_url}")
    
    # Create HTTP client
    headers = {
        "X-Api-Key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
        try:
            # Test connection
            response = await client.get(f"{radarr_url}/api/v3/system/status")
            response.raise_for_status()
            status = response.json()
            print(f"✅ Connected to Radarr {status.get('version', 'unknown')}")
            
            # Test movies from Ari Aster's picks
            movies_to_search = [
                "Cure",
                "The New World", 
                "Mishima: A Life in Four Chapters",
                "Walkabout",
                "Woman in the Dunes"
            ]
            
            print(f"\n🔍 Searching your library for Ari Aster's picks...")
            
            for movie_title in movies_to_search:
                print(f"\nSearching for: {movie_title}")
                
                # Search in library
                response = await client.get(
                    f"{radarr_url}/api/v3/movie",
                    params={"term": movie_title}
                )
                response.raise_for_status()
                movies = response.json()
                
                if movies:
                    for movie in movies:
                        title = movie.get('title', 'Unknown')
                        year = movie.get('year', 'Unknown')
                        status = "✅ Available" if movie.get('hasFile', False) else "❌ Missing"
                        monitored = "📊 Monitored" if movie.get('monitored', False) else "🚫 Not Monitored"
                        print(f"  Found: {title} ({year}) - {status} - {monitored}")
                else:
                    print(f"  ❌ Not found in library")
                    
                    # Search for movie externally (to add)
                    lookup_response = await client.get(
                        f"{radarr_url}/api/v3/movie/lookup",
                        params={"term": movie_title}
                    )
                    
                    if lookup_response.status_code == 200:
                        lookup_movies = lookup_response.json()
                        if lookup_movies:
                            print(f"  💡 Available to add:")
                            for lookup_movie in lookup_movies[:3]:  # Show top 3 results
                                title = lookup_movie.get('title', 'Unknown')
                                year = lookup_movie.get('year', 'Unknown')
                                tmdb_id = lookup_movie.get('tmdbId', 'N/A')
                                print(f"    - {title} ({year}) [TMDb: {tmdb_id}]")
                        else:
                            print(f"  ❌ Not found in external search")
            
            print(f"\n🎬 Search complete!")
            
        except httpx.HTTPStatusError as e:
            print(f"❌ HTTP error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_radarr_connection())