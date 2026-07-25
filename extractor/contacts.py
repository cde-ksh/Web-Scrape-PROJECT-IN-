import re
from urllib.parse import urlparse, urljoin
from typing import List, Dict, Any

def extract_emails(html_text: str) -> List[str]:
    if not html_text:
        return []

    email_pattern = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
    found = re.findall(email_pattern, html_text)
    
    clean_emails = set()
    ignored_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.css', '.js', '.wof', '.ttf')
    
    for email in found:
        email_lower = email.lower()
        if not email_lower.endswith(ignored_extensions) and len(email_lower) <= 100:
            clean_emails.add(email_lower)
            
    return sorted(list(clean_emails))


def extract_phone_numbers(html_text: str, soup=None) -> List[str]:
    """
    Extracts phone numbers from tel: links and regex pattern matching.
    Filters out numerical floats or version strings.
    """
    phones = set()

    # 1. Extract from <a href="tel:..."> tags
    if soup:
        for a in soup.find_all("a", href=True):
            href = a['href'].strip()
            if href.startswith("tel:"):
                clean_num = href.replace("tel:", "").strip()
                if len(clean_num) >= 7:
                    phones.add(clean_num)

    # 2. Extract using phone regex patterns
    if html_text:
        # Match international phone numbers: e.g., +1-800-555-0199, (555) 000-1234, +44 20 7946 0912
        phone_pattern = r'(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}'
        matches = re.findall(phone_pattern, html_text)
        for match in matches:
            match_str = match.strip()
            # Ignore numbers with decimal points (floats/versions like 29.000003)
            if '.' in match_str:
                continue
                
            digits_only = re.sub(r'\D', '', match_str)
            if 7 <= len(digits_only) <= 15:
                # Avoid matching simple year strings or repetitive sequences
                if not (len(digits_only) == 8 and digits_only.startswith(('19', '20'))):
                    if len(set(digits_only)) > 2:  # Avoid 666666666666
                        phones.add(match_str)

    return sorted(list(phones))[:10]  # Return top 10 unique matches


def extract_social_links(soup, base_url: str) -> Dict[str, List[str]]:
    """
    Extracts social media profile links from <a> tags.
    """
    social_platforms = {
        "linkedin": ["linkedin.com/company", "linkedin.com/in", "linkedin.com/pub"],
        "twitter": ["twitter.com", "x.com"],
        "facebook": ["facebook.com", "fb.com"],
        "instagram": ["instagram.com"],
        "youtube": ["youtube.com", "youtu.be"],
        "github": ["github.com"],
        "pinterest": ["pinterest.com"]
    }

    found_socials: Dict[str, List[str]] = {platform: [] for platform in social_platforms}

    if not soup:
        return found_socials

    for a in soup.find_all("a", href=True):
        href = a['href'].strip()
        if href.startswith("/"):
            href = urljoin(base_url, href)
            
        href_lower = href.lower()
        for platform, domains in social_platforms.items():
            for domain in domains:
                if domain in href_lower:
                    if href not in found_socials[platform]:
                        found_socials[platform].append(href)

    # Remove empty platform lists
    return {k: v for k, v in found_socials.items() if len(v) > 0}