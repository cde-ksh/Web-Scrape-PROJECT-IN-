import datetime
from typing import Dict, Any, List, Tuple

def calculate_composite_score(extracted_data: Dict[str, Any]) -> Dict[str, Any]:
    # -------------------------------------------------------------
    # 1. Initialization & Caps
    # -------------------------------------------------------------
    PILLAR_CAPS = {
        "security": 30,
        "identity": 25,
        "contacts": 20,
        "tech_infra": 15,
        "reputation": 10
    }
    
    raw_points = {k: 0 for k in PILLAR_CAPS}
    positive_factors: List[str] = []
    penalties: List[Tuple[str, int]] = []  # Keep text and numeric deduction coupled

    # Extract Common Objects
    ssl_info = extracted_data.get("7_ssl_certificate", {})
    safety_eval = extracted_data.get("11_safety_and_reputation", {})
    threat_flags = safety_eval.get("threat_flags", [])
    url = extracted_data.get("target_url", "")
    safety_status = safety_eval.get("safety_status")

    # -------------------------------------------------------------
    # PILLAR 1: Security & Encryption (Max 30)
    # -------------------------------------------------------------
    if url.startswith("https://"):
        raw_points["security"] += 10
        positive_factors.append("HTTPS Protocol enabled (+10)")
    else:
        penalties.append(("Insecure HTTP Protocol", 10))

    if ssl_info.get("has_ssl") and ssl_info.get("is_valid"):
        raw_points["security"] += 10
        positive_factors.append(f"Valid SSL Certificate issued by {ssl_info.get('issuer', 'Trusted CA')} (+10)")
    elif ssl_info.get("has_ssl"):
        penalties.append(("SSL Certificate is expired or invalid", 15))

    missing_headers = any("Missing security headers" in f for f in threat_flags)
    if safety_status == "SAFE":
        if not missing_headers:
            raw_points["security"] += 10
            positive_factors.append("All standard HTTP Security Headers present (+10)")
        else:
            raw_points["security"] += 5
            positive_factors.append("Partial HTTP Security Headers present (+5)")

    # -------------------------------------------------------------
    # PILLAR 2: Identity & Domain Age (Max 25)
    # -------------------------------------------------------------
    domain_creation = extracted_data.get("6_domain_creation", {})
    creation_date_str = domain_creation.get("creation_date")

    if creation_date_str and creation_date_str != "Unknown / Redacted":
        try:
            created_dt = datetime.datetime.strptime(creation_date_str, "%Y-%m-%d")
            age_days = (datetime.datetime.now() - created_dt).days
            age_years = age_days // 365
            
            if age_years >= 5:
                raw_points["identity"] += 15
                positive_factors.append(f"Established Domain Age ({age_years} years old) (+15)")
            elif age_years >= 1:
                raw_points["identity"] += 10
                positive_factors.append(f"Domain registered for over 1 year ({age_years} yr) (+10)")
            elif age_days > 30:
                raw_points["identity"] += 5
                positive_factors.append("Domain active for over 30 days (+5)")
            else:
                penalties.append(("Brand new domain registered within the last 30 days", 10))
        except Exception:
            raw_points["identity"] += 5

    company_name = extracted_data.get("2_company_name")
    if company_name and len(company_name) > 2:
        raw_points["identity"] += 5
        positive_factors.append(f"Verified Company Name: '{company_name}' (+5)")

    title = extracted_data.get("1_website_title")
    if title and len(title) > 3:
        raw_points["identity"] += 5
        positive_factors.append("Valid Website Title tag present (+5)")

    # -------------------------------------------------------------
    # PILLAR 3: Contacts & Social Transparency (Max 20)
    # -------------------------------------------------------------
    emails = extracted_data.get("3_emails", [])
    phones = extracted_data.get("4_phone_numbers", [])
    socials = extracted_data.get("5_social_links", {})

    if emails:
        raw_points["contacts"] += 7
        positive_factors.append(f"Public Contact Email found ({emails[0]}) (+7)")
    if phones:
        raw_points["contacts"] += 5
        positive_factors.append("Contact Phone Number listed (+5)")
    if socials:
        social_pts = min(len(socials) * 3, 8)
        raw_points["contacts"] += social_pts
        positive_factors.append(f"Linked Social Media Profiles ({', '.join(socials.keys())}) (+{social_pts})")

    # -------------------------------------------------------------
    # PILLAR 4: Technology & Infrastructure (Max 15)
    # -------------------------------------------------------------
    tech_stack = extracted_data.get("10_technology_stack", {})
    tech_list = (tech_stack.get("web_server", []) + 
                 tech_stack.get("frameworks_and_libraries", []) + 
                 tech_stack.get("cms_and_ecommerce", []))
    
    if tech_list:
        raw_points["tech_infra"] += 10
        positive_factors.append(f"Known Tech Stack detected ({', '.join(tech_list[:3])}) (+10)")

    if extracted_data.get("8_ip_address"):
        raw_points["tech_infra"] += 5
        positive_factors.append("DNS Resolution & IP Address verified (+5)")

    # -------------------------------------------------------------
    # PILLAR 5: Reputation & Tranco (Max 10)
    # -------------------------------------------------------------
    reviews = extracted_data.get("12_reviews_and_ratings", {})
    if reviews.get("rating_found"):
        raw_points["reputation"] += 3
        positive_factors.append(f"Customer Rating Schema found ({reviews.get('rating_value')}/{reviews.get('best_rating')}) (+3)")

    tranco_info = extracted_data.get("14_tranco_metrics", {})
    tranco_rank = tranco_info.get("tranco_rank")
    if tranco_info.get("is_ranked") and isinstance(tranco_rank, int):
        tranco_bonus = 5 if tranco_rank <= 1000 else (3 if tranco_rank <= 100000 else 2)
        raw_points["reputation"] += tranco_bonus
        positive_factors.append(f"Tranco Top Global Rank #{tranco_rank:,} (+{tranco_bonus})")

    if safety_status == "SAFE":
        raw_points["reputation"] += 2
        positive_factors.append("Clean Safety Audit (+2)")
    elif safety_status == "SUSPICIOUS":
        penalties.append(("Suspicious Security Audit", 15))
    elif safety_status == "UNSAFE":
        penalties.append(("CRITICAL: Unsafe Security Audit", 30))

    # Threat Flag Deductions
    for flag in threat_flags:
        if "Password input field found on unencrypted" in flag:
            penalties.append(("CRITICAL: Password form on unencrypted HTTP page", 40))
        if "Obfuscated JavaScript" in flag:
            penalties.append(("Obfuscated JavaScript code", 20))
        if "Phishing keyword detected" in flag:
            penalties.append((f"Phishing Content Detected: {flag}", 25))

    # -------------------------------------------------------------
    # Aggregation & Normalization
    # -------------------------------------------------------------
    capped_points = {k: min(raw_points[k], PILLAR_CAPS[k]) for k in PILLAR_CAPS}
    base_score = sum(capped_points.values())
    total_deductions = sum(amount for _, amount in penalties)
    
    final_score = min(max(base_score - total_deductions, 0), 100)

    # Minimum Floor override for high-rank trustworthy domains
    has_valid_ssl = ssl_info.get("is_valid", False)
    if tranco_rank and isinstance(tranco_rank, int) and tranco_rank <= 1000 and has_valid_ssl and safety_status == "SAFE":
        final_score = max(final_score, 88)

    # Unified Classification Map
    if final_score >= 85:
        grade, classification = "A", "High Trust / Authentic Domain"
    elif final_score >= 70:
        grade, classification = "B", "Moderate Trust"
    elif final_score >= 55:
        grade, classification = "C", "Fair / Use Caution"
    elif final_score >= 40:
        grade, classification = "D", "Low Trust / Suspicious"
    else:
        grade, classification = "F", "High Risk / Highly Suspicious or Unsafe"

    return {
        "overall_score": final_score,
        "grade": grade,
        "trust_classification": classification,
        "tranco_score": tranco_info.get("tranco_score", 0),
        "tranco_rank": tranco_rank if tranco_rank else "Unranked",
        "score_breakdown": {
            "security": f"{capped_points['security']}/{PILLAR_CAPS['security']}",
            "identity_and_domain": f"{capped_points['identity']}/{PILLAR_CAPS['identity']}",
            "contacts_and_transparency": f"{capped_points['contacts']}/{PILLAR_CAPS['contacts']}",
            "tech_and_infrastructure": f"{capped_points['tech_infra']}/{PILLAR_CAPS['tech_infra']}",
            "reputation_and_tranco": f"{capped_points['reputation']}/{PILLAR_CAPS['reputation']}"
        },
        "positive_trust_signals": positive_factors,
        "penalty_risk_signals": [f"{reason} (-{pts})" for reason, pts in penalties]
    }