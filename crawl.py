import requests
from bs4 import BeautifulSoup
import serpapi
import yaml
import argparse
import pandas as pd
import time
from datetime import datetime, timedelta
import re
import json

def extract_info(text):
    # Extract the number of days ago
    date_pattern = r'(\d+)\s+days\s+ago'
    date_match = re.search(date_pattern, text)
    
    if date_match:
        # Calculate the publication date
        days_ago = int(date_match.group(1))
        today = datetime.today()
        publication_date = today - timedelta(days=days_ago)
        publication_date_str = publication_date.strftime("%Y-%m-%d")
    else:
        publication_date_str = None
    
    # Extract the abstract (everything after 'days ago -')
    abstract_pattern = r'(\d+\s+days\s+ago\s*-\s*)(.*)'
    abstract_match = re.search(abstract_pattern, text)
    
    if abstract_match:
        abstract = abstract_match.group(2).strip()
    else:
        abstract = None
    
    return publication_date_str, abstract

def is_published_between(start_date, end_date, published_date):
    if start_date <= published_date <= end_date:
        return True
    else:
        return False

def clean_abstract(abstract):
    """
    Clean the abstract text by removing redundant markers such as '▽ More' and '△ Less'.

    Parameters:
        abstract (str): The raw abstract text.

    Returns:
        str: Cleaned abstract text.
    """
    if "▽ More" in abstract:
        parts = abstract.split("▽ More", 1)
        abstract = parts[-1]
    if "△ Less" in abstract:
        abstract = abstract.split("△ Less", 1)[0]
    return abstract.strip()

def format_date(date_string):
    """
    Convert a date string (e.g., 'Submitted 20 December, 2024') to 'YYYY-MM-DD' format.

    Parameters:
        date_string (str): The raw date string.

    Returns:
        str: The formatted date string in 'YYYY-MM-DD' format or 'Invalid date' if parsing fails.
    """
    try:
        # Remove "Submitted" and parse the date
        date_string = date_string.replace("Submitted", "").strip()
        parsed_date = datetime.strptime(date_string, "%d %B, %Y")
        return parsed_date.strftime("%Y-%m-%d")
    except ValueError:
        return "Invalid date"

def crawl_arxiv(base_url, from_date, to_date, keywords, size=200):
    """
    Scrape arXiv papers within a specified date range using pagination.

    Parameters:
        base_url (str): Base URL for the arXiv advanced search.
        from_date (str): Start date of the search range (YYYY-MM-DD format).
        to_date (str): End date of the search range (YYYY-MM-DD format).
        size (int): Number of results to fetch per page (default is 200).

    Returns:
        list: A list of dictionaries, each containing details of a paper
              such as title, abstract, authors, submission dates, categories, and more.
    """
    all_results = []  # To store all fetched results

    for keyword in keywords:
        keyword = keyword.replace(" ", "+")
        base_url_keyword = base_url.format(keyword)
        start = 0  # Pagination index

        while True:
            # Construct the query URL with pagination and date range
            url = (f"{base_url_keyword}&date-from_date={from_date}&date-to_date={to_date}"
                    f"&start={start}&size={size}")
            print(f"Fetching results: {from_date} to {to_date}, start={start}...")

            # Fetch the page and check response status
            response = requests.get(url)
            if response.status_code != 200:
                print(f"Failed to fetch data from arXiv: HTTP {response.status_code}")
                break

            # Parse the response content
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            # Extract details for each paper entry
            for result_item in soup.find_all('li', class_='arxiv-result'):
                # Extract title
                title_tag = result_item.find('p', class_='title')
                title = title_tag.text.strip() if title_tag else "No title"

                # Extract and clean abstract
                abstract_tag = result_item.find('p', class_='abstract')
                abstract = abstract_tag.text.strip().replace('\n', ' ') if abstract_tag else "No abstract"
                abstract = clean_abstract(abstract)

                # Extract authors
                authors_tag = result_item.find('p', class_='authors')
                authors = [a.text.strip() for a in authors_tag.find_all('a')] if authors_tag else []

                # Extract submission and announcement dates
                date_tag = result_item.find('p', class_='is-size-7')
                announced_date = date_tag.text.strip().split(';')[-1].strip() if date_tag else "No date"
                submitted_date = date_tag.text.strip().split(';')[0].strip() if date_tag else "No date"
                submitted_date = format_date(submitted_date) if "Submitted" in submitted_date else submitted_date

                # Extract comments
                comments_tag = result_item.find('p', class_='comments')
                comments = None
                if comments_tag:
                    comments = comments_tag.text.strip()
                    if "Comments:" in comments:
                        comments = comments.split("Comments:")[-1].strip()
                    else:
                        comments = "No comments"

                # Extract paper link
                link_tag = result_item.find('p', class_='list-title').find('a')
                link = link_tag['href'].strip() if link_tag else "No link"

                # Extract categories
                category_tag = result_item.find('div', class_='tags is-inline-block')
                categories = [cat.text.strip() for cat in category_tag.find_all('span')] if category_tag else []

                # Compile paper details into a dictionary
                results.append({
                    'title': title,
                    'abstract': abstract,
                    'link': link
                })

            # Break the loop if no results are found
            if not results:
                print("No more results for this range.")
                break

            # Append current page results to the main list
            all_results.extend(results)
            start += size  # Move to the next page
            time.sleep(1)  # Pause to avoid server overload

    return all_results



def crawl_scholar(paper_id, from_date, to_date, api_key):

    params = {
        "engine": "google_scholar",
        "cites": paper_id,
        "num": "20",
        "scisbd": "2",
        "api_key": api_key
    }

    search = serpapi.search(params)
    all_results = []
    for item in search["organic_results"]:
        published_date, abstract = extract_info(item["snippet"])
        if is_published_between(from_date, to_date, published_date):
            print("in range: ", published_date)
            all_results.append({
                "title": item["title"],
                "link": item["link"],
                "abstract": abstract,
            })
        else:
            print("not in range: ", published_date)

    return all_results


def main():
    parser = argparse.ArgumentParser(description="Read a YAML file.")
    parser.add_argument("--config", help="path to the config file")
    args = parser.parse_args()

    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)
    
    # crawl arxiv data
    from_date = config["from_date"].strftime('%Y-%m-%d')
    to_date = config["to_date"].strftime('%Y-%m-%d')
    result_arxiv = crawl_arxiv(config["base_url"], from_date, to_date, config["keywords"], size=200)

    # crawl scholar data
    result_scholar_ours = []
    for paper_ids in config["paper_ids"]:
        result_scholar_ours.extend(crawl_scholar(paper_ids, from_date, to_date, config["api_key"]))

    result_scholar_others = []
    for other_paper_ids in config["relevant_ids"]:
        result_scholar_others.extend(crawl_scholar(other_paper_ids, from_date, to_date, config["api_key"]))

    # merge and save the result
    title2item = {item["title"]: item for item in result_arxiv}
    for item in result_scholar_others:
        if item["title"] not in title2item:
            title2item[item["title"]] = item
    
    for item in result_scholar_ours:
        if item["title"] in title2item:
            del title2item[item["title"]]

    config_name = config["config_name"]
    with open("crawled_data/raw/to_connect_{}_{}_{}.json".format(config_name, from_date, to_date), "w") as f:
        json.dump(list(title2item.values()), f, indent=2)

    with open("crawled_data/raw/cite_us_{}_{}_{}.json".format(config_name, from_date, to_date), "w") as f:
        json.dump(result_scholar_ours, f, indent=2)



if __name__ == "__main__":
    main()

    # text = "50 days ago - With the emergence of large language models (LLMs), generative artificial intelligence has gained traction in lyrics creation. Compared with pre-trained language …"
    # date, abstract = extract_info(text)
    