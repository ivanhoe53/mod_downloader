# mod_downloader

A small Python script for downloading compatible CurseForge mod files for a specific Minecraft mod loader.

## Features

- Searches CurseForge for each mod by slug or name
- Supports these mod loaders:
  - any
  - forge
  - cauldron
  - liteloader
  - fabric
  - quilt
  - neoforge
- Finds the highest Minecraft version supported by all listed mods for the selected loader
- Downloads the matching mod jars into a version-specific output folder such as `mods_1.20.1`
- Handles common CurseForge download issues by falling back to direct CDN URLs when needed
- Reads the mod list from a plain text file

## Requirements

- Python 3
- A CurseForge API key stored in an environment variable named `CURSEFORGE_API_KEY`
- The `requests` and `python-dotenv` packages installed

Example `.env` file:

```env
CURSEFORGE_API_KEY=your_api_key_here
```

Install dependencies:

```bash
pip install requests python-dotenv
```

## How to use

1. Create a text file containing one mod per line.
   - Use CurseForge mod slugs when possible, such as:
     - `just-enough-items`
     - `create`
     - `jei`
   - You can also use names if the slug is not known.

Example `mods.txt`:

```text
create
just-enough-items
appleskin
```

2. Run the script:

```bash
python main.py mods.txt fabric
```

The script will:
- validate the mod loader name
- resolve each mod on CurseForge
- compare supported game versions across all mods
- choose the highest common Minecraft version
- download each mod into a folder like `mods_1.20.1`

## Supported loader names

Use one of these values as the second argument:

```text
any
forge
cauldron
liteloader
fabric
quilt
neoforge
```

## Example

```bash
python main.py mods.txt forge
```

If the selected mods all support `1.20.1` and `1.20.4`, the script chooses `1.20.4` as the highest common compatible version and downloads the files to `mods_1.20.4`.

## Notes

- The script exits early if any mod cannot be found on CurseForge.
- If no common version exists across all requested mods, the script stops with an error.
- The output folder is created automatically if it does not already exist.
