import json
from typing import Dict, Any, Optional

def extract_reviews_and_ratings(soup) -> Dict[str, Any]:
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


def estimate_traffic_indicators(domain: str, headers: Dict[str, str], ssl_info: Dict[str, Any]) -> Dict[str, Any]:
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
