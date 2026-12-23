"""Update citation with new version and date."""

import requests
import yaml

# Replace with your username and repo name
USERNAME = "scottprahl"
REPO = "lasermedia"
REQUEST_TIMEOUT = 30

# Fetch latest release date
response = requests.get(
    f"https://api.github.com/repos/{USERNAME}/{REPO}/releases/latest",
    timeout=REQUEST_TIMEOUT,
)
release_info = response.json()
release_date = release_info["published_at"].split("T")[0]
version = release_info["tag_name"]

# Read the existing CITATION.cff file
with open("CITATION.cff", "r", encoding="utf-8") as f:
    cff_data = yaml.safe_load(f)

# Create a flag to track if any change is made
changed = False

# Update the date-released field only if it's different
if cff_data.get("date-released") != release_date:
    cff_data["date-released"] = release_date
    changed = True

# Update the version field only if it's different
if cff_data.get("version") != version:
    cff_data["version"] = version
    changed = True

# Save the updated data back to CITATION.cff only if there was a change
if changed:
    with open("CITATION.cff", "w", encoding="utf-8") as f:
        yaml.dump(cff_data, f)
else:
    print("No change in release date or version. No update needed.")
