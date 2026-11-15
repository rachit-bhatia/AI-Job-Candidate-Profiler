import asyncio
from pathlib import Path
from urllib.parse import urlparse
from unstructured.partition.pdf import partition_pdf
import requests

GITHUB_API_URL = "https://api.github.com"
SUPPORTED_EXTENSIONS = {".md", ".txt"}

def parse_github_url(profile_url):
    """Extract the GitHub username from a profile URL."""
    parsed_url = urlparse(profile_url)
    parts = parsed_url.path.strip("/").split("/")

    if (parsed_url.netloc.lower() != "github.com") or len(parts) < 1:
        raise ValueError("Given URL is not a GitHub profile URL")

    owner = parts[0]
    return owner

def _fetch_repo_files(owner, repo):
    """Fetch supported root-level files for one repository."""
    get_repo_contents_api = f"{GITHUB_API_URL}/repos/{owner}/{repo['name']}/contents"
    response = requests.get(get_repo_contents_api, timeout=10)

    if response.status_code == 404:
        raise ValueError("GitHub repository not found")

    response.raise_for_status()
    directory_list = response.json()
    files = []
    for item in directory_list:
        if item.get("type") != "file":
            continue

        filename = item.get("name", "")
        if Path(filename).suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(item)
    return repo["name"], files


async def fetch_files(owner):
    """Fetch supported root-level files from the user's repositories asynchronously."""
    get_user_repos_api = f"{GITHUB_API_URL}/users/{owner}/repos"

    #fetching the repos owned by the user
    response = await asyncio.to_thread(
        requests.get,
        get_user_repos_api,
        params={
            "type": "owner",
            "sort": "updated",
            "per_page": 25,
            "page": 1,
        },
        timeout=10,
    )

    if response.status_code == 404:
        raise ValueError("GitHub profile not found")

    response.raise_for_status()
    user_repos = response.json()

    fetched_files = {}

    repo_results = await asyncio.gather(
        *(
            asyncio.to_thread(_fetch_repo_files, owner, repo)
            for repo in user_repos
        )
    )
    fetched_files.update(repo_results)

    return fetched_files

async def fetch_file_content(file_object):
    """Fetch the text content of a GitHub file."""
    download_url = file_object.get("download_url")

    if not download_url:
        raise ValueError("File not downloadable from repository")
    
    response = await asyncio.to_thread(requests.get, download_url, timeout=10)
    response.raise_for_status()
    return response.text

async def get_contents(profile_url):
    """Fetch supported file contents from a GitHub profile asynchronously."""
    username = parse_github_url(profile_url)
    fetched_files = await fetch_files(username)

    repo_contents = {}

    async def fetch_repo_contents(repo_name, files):
        contents = await asyncio.gather(
            *(fetch_file_content(file) for file in files)
        )
        return repo_name, {
            file.get("name"): content
            for file, content in zip(files, contents)
        }

    repo_results = await asyncio.gather(
        *(fetch_repo_contents(repo_name, files)
          for repo_name, files in fetched_files.items())
    )
    repo_contents.update(repo_results)

    return repo_contents

async def parse_pdf(filepath):
    """Extract text from a PDF file."""
    elements = await asyncio.to_thread(partition_pdf, filename=filepath)
    pdf_content = ""

    for element in elements:
        if hasattr(element, "text"):
            text = element.text
            pdf_content += text + "\n\n"

    return pdf_content

# print(get_contents("https://github.com/rachit-bhatia"))
# print(parse_pdf('/Users/rachit/Documents/Resumé/Machine Learning/CV 1/PandAI-AI_Engineer/RachitBhatia_CV.pdf'))