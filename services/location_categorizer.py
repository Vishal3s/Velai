from typing import List, Dict
import re
from models import JobPost

class LocationCategorizer:
    @staticmethod
    def categorize_jobs(jobs: List[JobPost]) -> Dict[str, List[JobPost]]:
        """Categorizes jobs by location type and city/region."""
        grouped: Dict[str, List[JobPost]] = {
            "All Jobs": jobs,
            "Remote": [],
            "Hybrid": [],
        }

        for job in jobs:
            loc_str = (job.location or "Remote").strip()
            loc_lower = loc_str.lower()

            # Mark Remote & Hybrid flags
            if "remote" in loc_lower or job.is_remote:
                job.is_remote = True
                job.location_category = "Remote"
                grouped["Remote"].append(job)

            if "hybrid" in loc_lower or job.is_hybrid:
                job.is_hybrid = True
                if job.location_category == "Unspecified":
                    job.location_category = "Hybrid"
                grouped["Hybrid"].append(job)

            # Determine specific location key (e.g. "Bengaluru, India", "New York, USA")
            # Extract main city/region name
            city_key = LocationCategorizer._extract_city_key(loc_str)
            if city_key:
                if city_key not in grouped:
                    grouped[city_key] = []
                grouped[city_key].append(job)
                if job.location_category == "Unspecified":
                    job.location_category = city_key

            if job.location_category == "Unspecified":
                job.location_category = loc_str or "On-Site"

        # Remove empty categories
        return {k: v for k, v in grouped.items() if len(v) > 0}

    @staticmethod
    def _extract_city_key(loc: str) -> str:
        """Extracts standard city or region identifier from location string."""
        if not loc or "remote" in loc.lower():
            return ""

        # Normalize common cities
        loc_clean = re.sub(r'\(.*?\)', '', loc).strip()
        parts = [p.strip() for p in loc_clean.split(",") if p.strip()]

        if not parts:
            return ""

        city = parts[0]
        country_or_state = parts[1] if len(parts) > 1 else ""

        if country_or_state:
            return f"{city.title()}, {country_or_state.title()}"
        return city.title()
