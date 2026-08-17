import os
from dotenv import load_dotenv
import sys
import requests

load_dotenv()

# ==========================================
# CONFIGURATION
# ==========================================
API_KEY = os.getenv("CURSEFORGE_API_KEY")
if not API_KEY:
	print("Error: CURSEFORGE_API_KEY not found in environment variables.")
	sys.exit(1)
print(f"Using CurseForge API Key: {API_KEY}")
HEADERS = {
    "Accept": "application/json",
    "x-api-key": API_KEY
}

GAME_ID = 432 # Minecraft Game ID on CurseForge
CLASS_ID = 6  # Minecraft Mods Class ID

# CurseForge API Enum values for Mod Loaders
MOD_LOADERS = {
    "any": 0,
    "forge": 1,
    "cauldron": 2,
    "liteloader": 3,
    "fabric": 4,
    "quilt": 5,
    "neoforge": 6
}

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def parse_mc_version(version_str):
    """Parses a Minecraft version string (e.g., '1.20.1') into a tuple of integers for sorting."""
    parts = []
    # Strip off any suffixes like '-snapshot' or '-rc1'
    clean_version = version_str.split('-')[0].split(' ')[0]
    for p in clean_version.split('.'):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)

def get_mod_data(mod_query):
    """Searches for a mod by slug (exact match) or by name (fallback)."""
    # Try searching by slug first (e.g., 'just-enough-items')
    url = f"https://api.curseforge.com/v1/mods/search?gameId={GAME_ID}&classId={CLASS_ID}&slug={mod_query}"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    data = response.json().get('data', [])
    if data:
        return data[0]
    
    # Fallback: search by free-text name
    url = f"https://api.curseforge.com/v1/mods/search?gameId={GAME_ID}&classId={CLASS_ID}&searchFilter={mod_query}"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    data = response.json().get('data', [])
    if data:
        return data[0]
    
    return None

def get_file_details(mod_id, file_id):
    """Fetches the download URL and filename for a specific file ID."""
    url = f"https://api.curseforge.com/v1/mods/{mod_id}/files/{file_id}"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    file_data = response.json().get('data', {})
    
    download_url = file_data.get('downloadUrl')
    filename = file_data.get('fileName', f"mod-{file_id}.jar")
    
    # Some mod authors disable third-party API downloads, resulting in a null downloadUrl.
    # We can reconstruct the edge URL as a reliable fallback.
    if not download_url:
        file_id_str = str(file_id)
        if len(file_id_str) >= 4:
            part1 = file_id_str[:4]
            part2 = file_id_str[4:]
            download_url = f"https://edge.forgecdn.net/files/{part1}/{part2}/{filename}"
            
    return download_url, filename

def download_file(url, filename, dest_folder="mods"):
    """Downloads a file in chunks to the target directory."""
    if not os.path.exists(dest_folder):
        os.makedirs(dest_folder)
        
    filepath = os.path.join(dest_folder, filename)
    print(f"Downloading {filename}...")
    
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    return filepath

# ==========================================
# MAIN LOGIC
# ==========================================
def main():
    if len(sys.argv) < 3:
        print("Usage: python mod_downloader.py <mods.txt> <api_name>")
        print("Supported APIs:", ", ".join(MOD_LOADERS.keys()))
        sys.exit(1)

    mods_file = sys.argv[1]
    api_name = sys.argv[2].lower()

    if api_name not in MOD_LOADERS:
        print(f"Error: Unknown API '{api_name}'. Supported APIs: {', '.join(MOD_LOADERS.keys())}")
        sys.exit(1)
        
    loader_enum = MOD_LOADERS[api_name]

    if not os.path.exists(mods_file):
        print(f"Error: Could not find file '{mods_file}'")
        sys.exit(1)

    with open(mods_file, 'r') as f:
        mod_queries = [line.strip() for line in f if line.strip()]

    print(f"Checking compatibility for {len(mod_queries)} mods on {api_name.capitalize()}...")
    
    # Store supported versions for each mod: { mod_slug: { game_version: file_id } }
    mod_support_map = {}
    mod_id_map = {}
    
    for query in mod_queries:
        mod = get_mod_data(query)
        if not mod:
            print(f"Error: Could not find mod matching '{query}' on CurseForge. Aborting.")
            sys.exit(1)
            
        mod_name = mod['name']
        mod_id = mod['id']
        mod_id_map[mod_name] = mod_id
        
        # Look through the latest file indexes to find matching mod loader files
        supported_versions = {}
        for file_idx in mod.get('latestFilesIndexes', []):
            # Accept files flagged explicitly for our loader OR flagged as "Any" (0)
            if file_idx['modLoader'] in (loader_enum, MOD_LOADERS['any']):
                supported_versions[file_idx['gameVersion']] = file_idx['fileId']
                
        if not supported_versions:
            print(f"Error: Mod '{mod_name}' does not have any files for {api_name.capitalize()}.")
            sys.exit(1)
            
        mod_support_map[mod_name] = supported_versions

    # Find the intersection of game versions that ALL mods support
    common_versions = None
    for mod_name, versions_dict in mod_support_map.items():
        if common_versions is None:
            common_versions = set(versions_dict.keys())
        else:
            common_versions.intersection_update(versions_dict.keys())

    if not common_versions:
        print("\nFailed to find a common Minecraft version that supports all provided mods.")
        sys.exit(1)

    # Determine the highest Minecraft version available
    highest_version = max(common_versions, key=parse_mc_version)
    
    print("\n" + "="*50)
    print(f"SUCCESS: Highest compatible Minecraft version is {highest_version}")
    print("="*50 + "\n")

    # Download the files
    for mod_name, versions_dict in mod_support_map.items():
        mod_id = mod_id_map[mod_name]
        file_id = versions_dict[highest_version]
        
        try:
            url, filename = get_file_details(mod_id, file_id)
            if not url:
                print(f"Skipping {mod_name}: Could not resolve a valid download link.")
                continue
                
            download_file(url, filename, dest_folder=f"mods_{highest_version}")
        except Exception as e:
            print(f"Failed to download {mod_name}: {e}")

    print(f"\nAll downloads completed. Files are saved in the 'mods_{highest_version}' folder.")

if __name__ == "__main__":
    main()