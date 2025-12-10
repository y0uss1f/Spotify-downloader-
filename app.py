from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
import time

# Initialize App
app = Flask(__name__, template_folder='.', static_folder='.')
CORS(app)

# --- CONFIGURATION ---
API_KEY = "ed9629e326msh96095a0f6e6bb77p14ef43jsnb7d61902b902"
API_HOST = "spotify-downloader9.p.rapidapi.com"

# --- SIMPLE MEMORY CACHE ---
# Stores results to make the site faster and save API calls
# Format: { "spotify_url": { "data": {...}, "timestamp": 12345 } }
cache = {}
CACHE_DURATION = 3600  # Keep data for 1 hour (3600 seconds)

def get_from_cache(url):
    if url in cache:
        item = cache[url]
        # Check if expired
        if time.time() - item['timestamp'] < CACHE_DURATION:
            return item['data']
        else:
            del cache[url] # Expired
    return None

def save_to_cache(url, data):
    cache[url] = {
        "data": data,
        "timestamp": time.time()
    }

# --- ROUTES ---

@app.route('/')
def home():
    # Serves your existing index.html
    return render_template('index.html')

@app.route('/api/process', methods=['POST'])
def process_link():
    try:
        # 1. Get Data from Frontend
        data = request.json
        spotify_url = data.get('url')
        
        if not spotify_url:
            return jsonify({"success": False, "message": "No URL provided"}), 400

        # 2. Check Cache (Speed Boost 🚀)
        cached_data = get_from_cache(spotify_url)
        if cached_data:
            print(f"⚡ Serving from Cache: {spotify_url}")
            return jsonify(cached_data)

        # 3. Determine Endpoint logic (same as your JS logic, but in Python)
        endpoint = "downloadSong"
        param = "songId"
        
        if "album" in spotify_url:
            endpoint = "downloadAlbum"
            param = "albumId"
        elif "playlist" in spotify_url:
            endpoint = "downloadPlaylist"
            param = "playlistId"

        # 4. Call RapidAPI (Securely 🔒)
        url = f"https://{API_HOST}/{endpoint}"
        querystring = {param: spotify_url}
        headers = {
            "x-rapidapi-key": API_KEY,
            "x-rapidapi-host": API_HOST
        }

        print(f"🔄 Fetching from API: {spotify_url}")
        response = requests.get(url, headers=headers, params=querystring)
        
        # 5. Handle Response
        if response.status_code == 429:
            return jsonify({"success": False, "message": "Server API Limit Reached. Try again later."}), 429
            
        json_data = response.json()

        # 6. Save to Cache and Return
        if json_data.get('success'):
            save_to_cache(spotify_url, json_data)
        
        return jsonify(json_data)

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == '__main__':
    # Run server
    app.run(host='0.0.0.0', port=5000)