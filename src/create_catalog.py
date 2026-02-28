"""
Script to access Standvirtual, collect available cars from initial page
and place information in Azure Sotorage account
"""

from datetime import datetime
import json
import logging
import time
import os
from typing import List, Dict
import random
import re
import unicodedata

from playwright.sync_api import sync_playwright, Playwright
from azure.storage.blob import BlobServiceClient


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",  # Log format
    handlers=[
        logging.StreamHandler(),  # Log to console
    ],
)
logging.getLogger("azure").setLevel(logging.WARNING)

WEBSITE = "https://www.standvirtual.com"
# Azure details
STORAGE_ACCOUNT_NAME = "devfmc0001"
STORAGE_ACCOUNT_KEY = os.getenv("AZURE_SA_KEY")
CONTAINER_NAME = "scrapping"
STORAGE_DIRECTORY = "st_makecatalog"

print("Key exists:", STORAGE_ACCOUNT_KEY is not None)
print("Key length:", len(STORAGE_ACCOUNT_KEY) if STORAGE_ACCOUNT_KEY else 0)

def normalize_brand_name(name: str) -> str:
    """
    Convert a brand name into a URL-safe slug.
    """
    logging.debug(f"Normalizing brand name: {name}")
    name = name.lower()
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode("ascii")
    name = name.replace("&", "-")
    name = re.sub(r"[^a-z0-9]+", "-", name)
    return name.strip("-")


def build_brand_url(brand: str) -> str:
    """
    Generate brand-specific URL from brand name for Standvirtual.
    """
    slug = normalize_brand_name(brand)
    url = f"{WEBSITE}/carros/{slug}?page=1"
    logging.debug(f"Built URL for brand '{brand}': {url}")
    return url


def brand_list_to_dict(brands: List) -> Dict:
    """Save extracted brands and available car counts to a JSON file\n
    List element expected format: 'str (int)' ie 'Mercedes-Benz (5200)'"""
    logging.info("Converting brand list to dictionary.")
    data = {"source": WEBSITE,
            "scraped_at": datetime.now().isoformat(),
            "brands": []}  # fmt: skip

    for elem in brands:
        # capture any text before ( and any digits inside ()
        match = re.search(r"^(.*?)\s*\((\d+)\)", elem)

        if match:  # remove any other elements that might have been attached
            name = match.group(1)
            number = int(match.group(2))
            make_clean = normalize_brand_name(name)
            data["brands"].append(
                {
                    "make": name,
                    "make_clean": make_clean,
                    "available_cars": number,
                    "starting_url": build_brand_url(make_clean),
                }
            )
    logging.info(f"Converted {len(data['brands'])} brands.")
    return data


def save_to_azure(parsed_dict: dict, filename: str = "make_catalog.json"):
    """
    Save the parsed dictionary to Azure Blob Storage
    as a JSON file in a date folder.
    """
    try:
        # Create the BlobServiceClient
        blob_service_client = BlobServiceClient(
            f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net",
            credential=STORAGE_ACCOUNT_KEY,
        )

        # Get the container client
        container_client = blob_service_client.get_container_client(
            CONTAINER_NAME
        )  # noqa: E501

        # Ensure the container exists
        if not container_client.exists():
            container_client.create_container()

        # Create a folder with the current date
        current_date = datetime.now().strftime("%Y%m%d%H%M")
        blob_path = f"{STORAGE_DIRECTORY}/{current_date}/{filename}"

        # Convert the dictionary to JSON
        json_data = json.dumps(parsed_dict, indent=2)

        # Upload the JSON data as a blob
        blob_client = container_client.get_blob_client(blob_path)
        blob_client.upload_blob(json_data, overwrite=True)

        logging.info(f"Successfully uploaded {blob_path} to Azure Blob Storage.") # noqa: E501
    except Exception as e:
        logging.error(f"Failed to upload to Azure Blob Storage: {e}")


def runner(playwright: Playwright):
    """Orchestrator"""
    # --- open browser and go to website
    chromium = playwright.firefox
    browser = chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(WEBSITE)

    # --- accept cookies, hover 1st then click
    try:
        page.get_by_text(
            "Aceitar todos os cookies"
        ).hover()  # string is the current option to accept all
        page.get_by_text("Aceitar todos os cookies").click(force=True)
    except Exception as e:
        logging.warning(f"No cookies needed or error occurred: {e}")

    time.sleep(random.uniform(0.5, 1.5))  # human delay

    # --- click <marca> radio button to trigger event and extract list
    try:
        page.locator('[aria-label="Marca"] button').click()
        makes = page.locator(
            "div[type='selectable'][role='radio']"
        ).evaluate_all(  # noqa: E501
            "els => els.map(el => el.getAttribute('aria-label'))"
        )
        logging.info(f"Extracted {len(makes)} elements.")
    except Exception as e:
        logging.error(f"Failed to extract brands: {e}")
        makes = []

    # --- browser does not need to be open for post processing
    browser.close()
    logging.info("Browser closed.")

    # --- parse list to dict
    parsed_dict = brand_list_to_dict(makes)

    # --- upload
    save_to_azure(parsed_dict, filename="make_catalog.json")
    # print(parsed_dict)


if __name__ == "__main__":
    logging.info("Starting the catalog creation process")
    with sync_playwright() as playwright:
        runner(playwright)
    logging.info("Catalog creation process completed")
