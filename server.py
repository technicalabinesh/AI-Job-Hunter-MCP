
import json
import re
import sqlite3
import urllib.parse
import urllib.request
import urllib.error
import unicodedata

from datetime import datetime, timezone
from html import unescape
from typing import Optional

from fastmcp import FastMCP


# =========================================================
# 1. MCP SERVER CONFIGURATION
# =========================================================

mcp = FastMCP("AI Job Hunter")

API_BASE = "https://jobsforceindia.com/api/public/v1"
DATABASE = "job_applications.db"

SKILLS = [
    "python",
    "sql",
    "mysql",
    "excel",
    "power bi",
    "tableau",
    "pandas",
    "numpy",
    "statistics",
    "machine learning",
    "data analysis",
    "data visualization",
    "matplotlib",
    "seaborn",
    "communication",
    "aws",
    "azure",
    "spark",
    "postgresql",
    "mongodb",
    "etl",
    "business analysis"
]

FRESHER_VALUES = {
    "fresher",
    "freshers",
    "0",
    "0 years",
    "no experience",
    "entry level"
}


# =========================================================
# 2. DATABASE INITIALIZATION
# =========================================================

def init_database():

    with sqlite3.connect(DATABASE) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS applications (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                job_title TEXT NOT NULL,

                company TEXT,

                job_url TEXT,

                status TEXT NOT NULL,

                applied_date TEXT,

                notes TEXT

            )
        """)


init_database()


# =========================================================
# 3. API REQUEST
# =========================================================

def api_get(endpoint: str, params: Optional[dict] = None):

    url = f"{API_BASE}/{endpoint.lstrip('/')}"

    if params:

        query_string = urllib.parse.urlencode(params)

        url = f"{url}?{query_string}"

    request = urllib.request.Request(

        url,

        headers={
            "User-Agent": "AI-Job-Hunter-MCP/2.0",
            "Accept": "application/json"
        }

    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=25
        ) as response:

            return json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:

        if error.code == 404:

            raise ValueError(
                "API endpoint or job was not found (HTTP 404)."
            )

        if error.code == 410:

            raise ValueError(
                "This job or endpoint is no longer available."
            )

        if error.code == 429:

            raise ValueError(
                "API rate limit reached. Try again later."
            )

        raise ValueError(
            f"Job API error: HTTP {error.code}"
        )

    except urllib.error.URLError as error:

        raise ValueError(
            f"Could not connect to job API: {error.reason}"
        )

    except TimeoutError:

        raise ValueError(
            "Job API request timed out."
        )

    except json.JSONDecodeError:

        raise ValueError(
            "Job API returned invalid JSON."
        )


# =========================================================
# 4. GENERAL HELPER FUNCTIONS
# =========================================================

def clean_html(value):

    if value is None:
        return ""

    value = re.sub(
        r"<[^>]+>",
        " ",
        str(value)
    )

    value = unescape(value)

    return re.sub(
        r"\s+",
        " ",
        value
    ).strip()


def first_value(data, *keys):

    if not isinstance(data, dict):
        return None

    for key in keys:

        value = data.get(key)

        if isinstance(value, str) and value.strip():
            return value.strip()

        if isinstance(value, (int, float)):
            return value

    return None


def extract_jobs(data):

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        for key in [
            "jobs",
            "data",
            "results",
            "items"
        ]:

            value = data.get(key)

            if isinstance(value, list):
                return value

            if isinstance(value, dict):

                nested = extract_jobs(value)

                if nested:
                    return nested

    return []


def normalize_text(value):

    value = unicodedata.normalize(
        "NFKC",
        str(value or "")
    )

    return re.sub(
        r"\s+",
        " ",
        value
    ).strip().lower()


# =========================================================
# 5. COMPANY EXTRACTION
# =========================================================

def extract_company(job):

    company_data = job.get("company")

    if isinstance(company_data, dict):

        company = (
            company_data.get("name")
            or company_data.get("display_name")
            or company_data.get("company_name")
            or company_data.get("legal_name")
        )

    elif isinstance(company_data, str):

        company = company_data.strip()

    else:

        company = None

    if not company:

        company = first_value(
            job,
            "company_name",
            "employer_name",
            "organization"
        )

    if not company:

        employer = job.get("employer")

        if isinstance(employer, dict):

            company = first_value(
                employer,
                "name",
                "display_name"
            )

        elif isinstance(employer, str):

            company = employer.strip()

    return company or None


# =========================================================
# 6. DESCRIPTION EXTRACTION
# =========================================================

def extract_description(job):

    description = first_value(
        job,
        "description",
        "job_description",
        "description_text",
        "summary"
    )

    if isinstance(description, dict):

        description = first_value(
            description,
            "text",
            "content",
            "value"
        )

    if not description:
        return None

    cleaned = clean_html(description)

    return cleaned if cleaned else None


# =========================================================
# 7. LOCATION EXTRACTION
# =========================================================

def extract_location(job):

    location = job.get("location")

    if isinstance(location, dict):

        parts = [
            location.get("city"),
            location.get("state"),
            location.get("country")
        ]

        return ", ".join(
            str(part)
            for part in parts
            if part
        ) or None

    if isinstance(location, str) and location.strip():

        return location.strip()

    return first_value(
        job,
        "city",
        "location_name"
    )


# =========================================================
# 8. EXPERIENCE EXTRACTION
# =========================================================

def extract_experience(job):

    experience = job.get("experience")

    if isinstance(experience, dict):

        minimum = experience.get("min_years")

        maximum = experience.get("max_years")

        label = experience.get("label")

    else:

        minimum = job.get("min_experience")

        maximum = job.get("max_experience")

        label = (
            experience
            or job.get("experience_level")
            or job.get("experience_years")
        )

    try:

        if minimum is not None and maximum is not None:

            return (
                float(minimum),
                float(maximum),
                str(label or "")
            )

    except (ValueError, TypeError):

        pass

    if label:

        label_text = str(label).lower()

        match = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)",
            label_text
        )

        if match:

            return (
                float(match.group(1)),
                float(match.group(2)),
                str(label)
            )

        if re.search(
            r"\bintern(ship)?\b",
            label_text
        ):

            return None, None, str(label)

    return None, None, str(label or "")


def is_strict_fresher_job(job):

    title = str(
        first_value(
            job,
            "title",
            "job_title"
        ) or ""
    ).lower()

    # Internship titles are accepted.
    if re.search(
        r"\bintern(ship)?\b",
        title
    ):

        return True

    minimum, maximum, label = extract_experience(job)

    # Unknown experience is rejected.
    if minimum is None or maximum is None:

        return False

    # Accept only 0 to maximum 1 year.
    return (
        minimum == 0
        and maximum <= 1
        and maximum >= 0
    )


# =========================================================
# 9. WORK MODE NORMALIZATION
# =========================================================

def normalize_work_mode(job):

    location = job.get("location")

    remote_flag = None

    if isinstance(location, dict):

        remote_flag = location.get("remote")

    raw = (
        first_value(
            job,
            "work_mode",
            "workplace_type",
            "mode"
        )
        or ""
    )

    value = str(raw).lower().strip()

    if "hybrid" in value:
        return "Hybrid"

    if "remote" in value:
        return "Remote"

    if any(
        word in value
        for word in [
            "onsite",
            "on-site",
            "office"
        ]
    ):

        return "On-site"

    if remote_flag is True:
        return "Remote"

    # remote=False does not prove onsite.
    return "Not specified"


# =========================================================
# 10. SALARY EXTRACTION
# =========================================================

def extract_salary(job):

    salary = job.get("salary")

    if isinstance(salary, dict):

        return (
            salary.get("label")
            or "Not provided"
        )

    if salary:

        return str(salary)

    return str(
        first_value(
            job,
            "pay",
            "salary_range"
        ) or "Not provided"
    )


# =========================================================
# 11. JOB URL EXTRACTION
# =========================================================

def extract_job_urls(job):

    job_url = first_value(
        job,
        "url",
        "job_url"
    )

    apply_url = first_value(
        job,
        "apply_url",
        "application_url"
    )

    return job_url, apply_url


# =========================================================
# 12. DUPLICATE DETECTION
# =========================================================

def get_job_identity(job):

    job_id = first_value(
        job,
        "id",
        "job_id",
        "uuid"
    )

    if job_id:

        return "id:" + str(job_id)

    job_url, apply_url = extract_job_urls(job)

    url = apply_url or job_url

    if url:

        parsed = urllib.parse.urlparse(str(url))

        return (
            "url:"
            + parsed.netloc.lower()
            + parsed.path.rstrip("/").lower()
        )

    title = first_value(
        job,
        "title",
        "job_title"
    )

    company = extract_company(job)

    location = extract_location(job)

    return "|".join([
        normalize_text(title),
        normalize_text(company),
        normalize_text(location)
    ])


# =========================================================
# 13. METADATA QUALITY SCORE
# =========================================================

def score_job_metadata(job):

    company = extract_company(job)

    description = extract_description(job)

    location = extract_location(job)

    minimum, maximum, label = extract_experience(job)

    salary = extract_salary(job)

    job_url, apply_url = extract_job_urls(job)

    score = 0

    if company:
        score += 25

    if description:
        score += 25

    if location:
        score += 15

    if minimum is not None and maximum is not None:
        score += 15

    if salary != "Not provided":
        score += 10

    if job_url or apply_url:
        score += 10

    return score


# =========================================================
# 14. FORMAT NORMALIZED JOB
# =========================================================

def normalize_job(job):

    company = extract_company(job)

    description = extract_description(job)

    location = extract_location(job)

    minimum, maximum, experience_label = extract_experience(job)

    job_url, apply_url = extract_job_urls(job)

    title = first_value(
        job,
        "title",
        "job_title"
    ) or "Not provided"

    return {

        "id": first_value(
            job,
            "id",
            "job_id",
            "uuid"
        ),

        "title": title,

        "company": company,

        "location": location,

        "work_mode": normalize_work_mode(job),

        "experience": experience_label or "Not provided",

        "experience_min_years": minimum,

        "experience_max_years": maximum,

        "salary": extract_salary(job),

        "description": description,

        "job_url": job_url,

        "apply_url": apply_url,

        "source": str(
            first_value(
                job,
                "source"
            ) or "JobsForce India"
        ),

        "metadata_score": score_job_metadata(job),

        "missing_fields": [
            field
            for field, value in [
                ("company", company),
                ("description", description),
                ("location", location),
                ("job_url", job_url)
            ]
            if not value
        ]

    }


# =========================================================
# 15. LIVE JOB SEARCH
# =========================================================

@mcp.tool()
def search_jobs(
    role: str,
    location: str = "",
    experience: str = "fresher",
    results_per_page: int = 20,
    page: int = 1,
    work_mode: str = "",
    job_type: str = "",
    include_incomplete: bool = False
) -> dict:

    """
    Search current job listings from JobsForce India.

    Parameters:

    role:
        Job title, for example Data Analyst.

    location:
        City or location, for example Chennai.

    experience:
        Use fresher for strict fresher filtering.
        Only internships or explicitly stated 0-1 year
        experience roles will be accepted.

    results_per_page:
        Number of API results to request, maximum 20.

    page:
        API result page.

    work_mode:
        Optional Remote, Hybrid or On-site filter.

    job_type:
        Optional job type filter.

    include_incomplete:
        False: Reject jobs missing company or description.
        True: Keep incomplete jobs and flag missing fields.

    Ranking:
        Jobs are ranked by metadata completeness.
        This is not independent employer verification.
    """

    if not role or not role.strip():

        return {
            "success": False,
            "error": "Please provide a job role.",
            "jobs": []
        }

    results_per_page = max(
        1,
        min(results_per_page, 20)
    )

    page = max(1, page)

    is_fresher_search = (
        experience.strip().lower()
        in FRESHER_VALUES
    )

    params = {

        "q": role.strip(),

        "per_page": results_per_page,

        "page": page

    }

    if location.strip():

        params["city"] = location.strip()

    if is_fresher_search:

        # API-side hints only.
        # Local filtering below is authoritative.

        params["fresher"] = "true"

        params["experience_years"] = 0

    elif experience.strip().isdigit():

        params["experience_years"] = int(
            experience.strip()
        )

    if job_type.strip():

        params["job_type"] = job_type.strip()

    if work_mode.strip():

        params["work_mode"] = work_mode.strip()

    try:

        data = api_get(
            "jobs",
            params
        )

        raw_jobs = extract_jobs(data)

        seen = set()

        accepted = []

        stats = {

            "received": len(raw_jobs),

            "invalid_records": 0,

            "duplicates_removed": 0,

            "fresher_rejected": 0,

            "missing_company_rejected": 0,

            "missing_description_rejected": 0,

            "work_mode_rejected": 0,

            "accepted": 0

        }

        for job in raw_jobs:

            if not isinstance(job, dict):

                stats["invalid_records"] += 1

                continue

            # Strict fresher filtering.

            if (
                is_fresher_search
                and not is_strict_fresher_job(job)
            ):

                stats["fresher_rejected"] += 1

                continue

            identity = get_job_identity(job)

            if identity in seen:

                stats["duplicates_removed"] += 1

                continue

            seen.add(identity)

            normalized = normalize_job(job)

            # Reject missing company.

            if (
                not normalized["company"]
                and not include_incomplete
            ):

                stats["missing_company_rejected"] += 1

                continue

            # Reject missing description.

            if (
                not normalized["description"]
                and not include_incomplete
            ):

                stats["missing_description_rejected"] += 1

                continue

            # Work mode filter.

            if work_mode.strip():

                requested_mode = work_mode.strip().lower()

                actual_mode = normalized["work_mode"].lower()

                if requested_mode not in actual_mode:

                    stats["work_mode_rejected"] += 1

                    continue

            normalized["fresher_eligible"] = (
                True if is_fresher_search else None
            )

            accepted.append(normalized)

        # Highest metadata completeness first.

        accepted.sort(
            key=lambda item: item["metadata_score"],
            reverse=True
        )

        stats["accepted"] = len(accepted)

        return {

            "success": True,

            "query": {

                "role": role,

                "location": location or "All locations",

                "experience": experience,

                "strict_fresher_filter": is_fresher_search,

                "include_incomplete": include_incomplete,

                "page": page

            },

            "total_returned": len(accepted),

            "quality_stats": stats,

            "jobs": accepted,

            "note": (
                "Metadata completeness ranking is not proof of "
                "employer identity or live vacancy availability. "
                "Check the original application page."
            )

        }

    except Exception as error:

        return {

            "success": False,

            "error": str(error),

            "jobs": []

        }


# =========================================================
# 16. GET JOB DETAILS
# =========================================================

@mcp.tool()
def get_job_details(job_id: str) -> dict:

    """
    Attempt to retrieve a job using its API ID.

    IMPORTANT:
    The /jobs/{job_id} endpoint must be supported by
    the provider. If unsupported, this tool reports
    the API error instead of inventing job details.
    """

    if not job_id or not job_id.strip():

        return {
            "success": False,
            "error": "Please provide a valid job ID."
        }

    try:

        data = api_get(
            f"jobs/{urllib.parse.quote(job_id.strip())}"
        )

        if (
            isinstance(data, dict)
            and isinstance(data.get("job"), dict)
        ):

            data = data["job"]

        if not isinstance(data, dict):

            return {
                "success": False,
                "error": "Unexpected job details response."
            }

        normalized = normalize_job(data)

        return {
            "success": True,
            "job": normalized
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error),
            "note": (
                "The provider may not support this job-details "
                "endpoint. Verify its API documentation."
            )
        }


# =========================================================
# 17. JOB DESCRIPTION ANALYZER
# =========================================================

@mcp.tool()
def analyze_job_description(
    job_description: str
) -> dict:

    """
    Identify known technical and professional skills
    from a job description.
    """

    if not job_description.strip():

        return {
            "success": False,
            "error": "Please provide a job description."
        }

    jd = job_description.lower()

    found_skills = [

        skill

        for skill in SKILLS

        if re.search(
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)",
            jd
        )

    ]

    return {

        "success": True,

        "total_skills": len(found_skills),

        "skills": found_skills,

        "note": (
            "Keyword-based skill identification. "
            "It does not measure actual proficiency."
        )

    }


# =========================================================
# 18. SKILL GAP ANALYZER
# =========================================================

@mcp.tool()
def skill_gap_analyzer(
    current_skills: str,
    target_role: str = "Data Analyst"
) -> dict:

    """
    Compare current skills against a built-in role checklist.
    """

    role_skills = {

        "data analyst": [
            "sql",
            "excel",
            "python",
            "power bi",
            "statistics",
            "pandas",
            "data visualization"
        ],

        "business analyst": [
            "sql",
            "excel",
            "power bi",
            "communication",
            "business analysis",
            "statistics"
        ],

        "bi analyst": [
            "sql",
            "excel",
            "power bi",
            "tableau",
            "data visualization",
            "statistics"
        ],

        "data scientist": [
            "python",
            "sql",
            "statistics",
            "machine learning",
            "pandas",
            "numpy"
        ]

    }

    role_key = target_role.strip().lower()

    required = role_skills.get(role_key)

    if required is None:

        return {

            "success": False,

            "error": "Role not found.",

            "available_roles": [
                "Data Analyst",
                "Business Analyst",
                "BI Analyst",
                "Data Scientist"
            ]

        }

    current = current_skills.lower()

    learned = [

        skill

        for skill in required

        if re.search(
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)",
            current
        )

    ]

    missing = [

        skill

        for skill in required

        if skill not in learned

    ]

    return {

        "success": True,

        "target_role": target_role,

        "total_required": len(required),

        "skills_covered": len(learned),

        "skills_to_learn": len(missing),

        "current_skills": learned,

        "missing_skills": missing

    }


# =========================================================
# 19. RESUME MATCHER
# =========================================================

@mcp.tool()
def match_resume(
    resume_text: str,
    job_description: str
) -> dict:

    """
    Compare resume keywords with job description keywords.

    The score measures keyword overlap only.
    It is not an AI hiring prediction.
    """

    if (
        not resume_text.strip()
        or not job_description.strip()
    ):

        return {

            "success": False,

            "error": (
                "Please provide both resume text "
                "and job description."
            )

        }

    resume = resume_text.lower()

    jd = job_description.lower()

    required_skills = [

        skill

        for skill in SKILLS

        if re.search(
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)",
            jd
        )

    ]

    if not required_skills:

        return {

            "success": False,

            "error": "No recognized skills found in job description."

        }

    matched = [

        skill

        for skill in required_skills

        if re.search(
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)",
            resume
        )

    ]

    missing = [

        skill

        for skill in required_skills

        if skill not in matched

    ]

    score = round(
        len(matched) / len(required_skills) * 100,
        2
    )

    return {

        "success": True,

        "keyword_match_score": score,

        "required_skills": required_skills,

        "matched_skills": matched,

        "missing_skills": missing,

        "note": (
            "Keyword overlap only. This is not a measure "
            "of actual skill proficiency or hiring probability."
        )

    }


# =========================================================
# 20. TRACK JOB APPLICATION
# =========================================================

@mcp.tool()
def track_application(
    job_title: str,
    company: str = "",
    job_url: str = "",
    status: str = "Applied",
    notes: str = ""
) -> dict:

    """
    Save an application in the SQLite database.

    Allowed statuses:
    Applied, Pending, Interview, Rejected, Selected.
    """

    allowed_statuses = [
        "Applied",
        "Pending",
        "Interview",
        "Rejected",
        "Selected"
    ]

    if not job_title.strip():

        return {
            "success": False,
            "error": "Please provide a job title."
        }

    normalized_status = next(

        (
            item
            for item in allowed_statuses
            if item.lower() == status.strip().lower()
        ),

        None

    )

    if normalized_status is None:

        return {
            "success": False,
            "error": (
                "Invalid status. Use: "
                + ", ".join(allowed_statuses)
            )
        }

    applied_date = datetime.now(
        timezone.utc
    ).isoformat()

    try:

        with sqlite3.connect(DATABASE) as connection:

            cursor = connection.execute("""

                INSERT INTO applications
                (
                    job_title,
                    company,
                    job_url,
                    status,
                    applied_date,
                    notes
                )

                VALUES (?, ?, ?, ?, ?, ?)

            """, (

                job_title.strip(),

                company.strip(),

                job_url.strip(),

                normalized_status,

                applied_date,

                notes.strip()

            ))

            application_id = cursor.lastrowid

        return {

            "success": True,

            "message": "Application saved successfully.",

            "application_id": application_id,

            "job_title": job_title,

            "company": company or "Not provided",

            "status": normalized_status,

            "applied_date": applied_date

        }

    except sqlite3.Error as error:

        return {
            "success": False,
            "error": f"Database error: {error}"
        }


# =========================================================
# 21. VIEW APPLICATIONS
# =========================================================

@mcp.tool()
def view_applications() -> dict:

    """
    View all job applications saved in SQLite.
    """

    try:

        with sqlite3.connect(DATABASE) as connection:

            connection.row_factory = sqlite3.Row

            rows = connection.execute("""

                SELECT *

                FROM applications

                ORDER BY id DESC

            """).fetchall()

        applications = [
            dict(row)
            for row in rows
        ]

        return {

            "success": True,

            "total_applications": len(applications),

            "applications": applications

        }

    except sqlite3.Error as error:

        return {
            "success": False,
            "error": str(error)
        }


# =========================================================
# 22. RUN MCP SERVER
# =========================================================

if __name__ == "__main__":

    mcp.run()
