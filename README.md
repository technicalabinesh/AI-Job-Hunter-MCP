# AI-Job-Hunter-MCP

An AI-powered Job Hunter MCP server built with **Python** and **FastMCP** that helps discover fresher-friendly roles, filter listings by experience and location, analyze job descriptions, match resumes, identify skill gaps, and track applications locally.

## Features

- **Fresher-Friendly Job Discovery:** Search entry-level and early-career opportunities.
- **Smart Filtering:** Narrow roles by experience level, location, and target keywords.
- **JD & Resume Matching:** Compare job descriptions against your resume and surface missing skills or keywords.
- **Application Tracking:** Persist job search and application records in SQLite (`job_applications.db`).
- **MCP Integration:** Expose tools to MCP-compatible clients (such as Claude Desktop, Cursor, or custom FastMCP hosts).

## Repository Structure

AI-Job-Hunter-MCP/
├── .env                  # Environment variables & API keys (do not commit secrets)
├── LICENSE               # Apache-2.0 License
├── README.md             # Project documentation
├── job_applications.db   # SQLite database for tracking applications
└── server.py             # FastMCP server entrypoint and tool definitions

## Prerequisites

- **Python 3.10+**
- An MCP-compatible client (e.g., Claude Desktop or MCP Inspector)
- Required Python packages (`fastmcp`, `python-dotenv`, plus any HTTP/DB/LLM dependencies used in `server.py`)

## Installation & Setup

1. Clone the repository:
   git clone https://github.com/technicalabinesh/AI-Job-Hunter-MCP.git
   cd AI-Job-Hunter-MCP

2. Create and activate a virtual environment:
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate

3. Install dependencies:
   pip install fastmcp python-dotenv

4. Configure environment variables:
   Check `.env` and add any required API keys or configuration values.
   > **Security note:** Make sure `.env` does not contain live secrets in public commits—use a `.env.example` template and add `.env` to `.gitignore`.

## Running the MCP Server

Start the server directly:
python server.py

Or run with the FastMCP CLI (depending on how `mcp` is exposed in `server.py`):
fastmcp run server.py

## Example MCP Client Configuration

{
  "mcpServers": {
    "ai-job-hunter": {
      "command": "python",
      "args": ["server.py"],
      "cwd": "/path/to/AI-Job-Hunter-MCP"
    }
  }
}

## Database (`job_applications.db`)

Application history and statuses are stored locally in `job_applications.db`. You can inspect tables with SQLite or query them in Python for analytics (e.g., application funnel counts, top missing skills, or response rates).

## Roadmap / Ideas

- [ ] Add `requirements.txt` / `pyproject.toml` and `.env.example`
- [ ] Document exact MCP tool names, input schemas, and sample outputs
- [ ] Add resume PDF/DOCX parsing and exportable CSV/dashboard summaries
- [ ] Add unit tests for filtering, skill-gap scoring, and SQLite CRUD operations

## Author

- **Abinesh M** ([@technicalabinesh](https://github.com/technicalabinesh))

## License

Licensed under the [Apache-2.0 License](LICENSE).
