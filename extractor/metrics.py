import json
import math
import requests
from typing import Dict, Any, Optional

def extract_reviews_and_ratings(soup) -> Dict[str, Any]:
    """
    Scrapes review ratings and review counts from JSON-LD schema (AggregateRating / Review).
    """
    if not soup:
        return {"rating_value": None, "review_count": 0, "best_rating": 5, "rating_found": False}

    scripts = soup.find_all("script", type="application/ld+json")
    for script in scripts:
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
            items = data if isinstance(data, list) else [data]
            
            for item in items:
                if isinstance(item, dict):
                    # Check direct aggregateRating
                    rating_data = item.get("aggregateRating") or item.get("rating")
                    
                    if not rating_data and item.get("@type") == "AggregateRating":
                        rating_data = item
                        
                    if rating_data and isinstance(rating_data, dict):
                        rating_val = rating_data.get("ratingValue")
                        review_cnt = rating_data.get("reviewCount") or rating_data.get("ratingCount") or 0
                        best_val = rating_data.get("bestRating") or 5
                        
                        if rating_val is not None:
                            return {
                                "rating_value": str(rating_val),
                                "review_count": int(review_cnt),
                                "best_rating": str(best_val),
                                "rating_found": True
                            }
        except (json.JSONDecodeError, TypeError):
            continue

    return {
        "rating_value": "N/A",
        "review_count": 0,
        "best_rating": "5",
        "rating_found": False
    }


def get_tranco_metrics(domain: str) -> Dict[str, Any]:
    """
    Queries the official Tranco REST API (tranco-list.eu) for top 1M global domain popularity rank
    and calculates a normalized Tranco Score (0 - 100).
    """
    domain = domain.lower().strip()
    if domain.startswith("www."):
        domain = domain[4:]

    try:
        url = f"https://tranco-list.eu/api/ranks/domain/{domain}"
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=4)
        
        if response.status_code == 200:
            data = response.json()
            ranks = data.get("ranks", [])
            if ranks and len(ranks) > 0:
                rank_entry = ranks[0]
                rank_num = rank_entry.get("rank")
                if rank_num and isinstance(rank_num, int):
                    # Calculate Tranco Score on a 0 - 100 log scale
                    tranco_score = round(max(0.0, 100.0 - (math.log10(rank_num) * 16.66)), 1)
                    
                    if rank_num <= 1000:
                        tier = "Top 1K Global Website"
                    elif rank_num <= 10000:
                        tier = "Top 10K Global Website"
                    elif rank_num <= 100000:
                        tier = "Top 100K Global Website"
                    else:
                        tier = "Top 1M Global Website"

                    return {
                        "is_ranked": True,
                        "tranco_rank": rank_num,
                        "tranco_score": tranco_score,
                        "tranco_tier": tier,
                        "list_date": rank_entry.get("date")
                    }
    except Exception:
        pass

    return {
        "is_ranked": False,
        "tranco_rank": "Unranked (> 1,000,000)",
        "tranco_score": 0.0,
        "tranco_tier": "Unranked Website",
        "list_date": None
    }


def estimate_traffic_indicators(domain: str, headers: Dict[str, str], ssl_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Estimates domain popularity and traffic tier based on CDN infrastructure,
    SSL certificate authority tier, and security configuration.
    """
    headers_lower = {k.lower(): v.lower() for k, v in headers.items()}
    server = headers_lower.get("server", "")
    
    # CDN / High-Traffic Indicators
    has_global_cdn = any(cdn in server or cdn in headers_lower for cdn in ["cloudflare", "cloudfront", "akamai", "fastly"])
    
    if has_global_cdn:
        traffic_tier = "High Traffic / Enterprise CDN (Estimated > 100K monthly visits)"
    elif ssl_info.get("has_ssl") and ssl_info.get("is_valid"):
        traffic_tier = "Moderate / Active Web Presence"
    else:
        traffic_tier = "Low / Emerging Web Presence"

    return {
        "estimated_traffic_tier": traffic_tier,
        "uses_global_cdn": has_global_cdn
    }
