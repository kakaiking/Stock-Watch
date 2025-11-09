# Kenya Investor Hub

A web application that aggregates business and financial news from multiple Kenyan news sources, providing investors and business professionals with a centralized platform to stay informed.

## Features

- **Multi-Source News Aggregation**: Fetches news from 7+ curated Kenyan business news sources
- **Company-Specific Search**: Filter news by NSE-listed companies (Safaricom, Equity Group, KCB Group, etc.)
- **Google News Integration**: Includes Google News search for comprehensive coverage
- **Smart Caching**: 15-minute cache with automatic background updates for faster performance
- **Filtering & Sorting**: Filter by source, sort by date (ascending/descending)
- **Pagination**: View articles in pages of 10 for easy navigation
- **Modern UI**: Clean, dark-themed interface optimized for readability

## Requirements

- Python 3.7 or higher
- Internet connection (for fetching news feeds)

## Installation

1. **Clone or download this repository**

2. **Install required Python packages:**
   ```bash
   pip install requests python-dateutil
   ```

   Or if using a virtual environment (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   pip install requests python-dateutil
   ```

## Running the Application

1. **Navigate to the project directory:**
   ```bash
   cd "Web Scrap"
   ```

2. **Start the server:**
   ```bash
   python app.py
   ```

3. **Open your web browser and navigate to:**
   ```
   http://localhost:8000
   ```

The server will:
- Start on `localhost:8000`
- Fetch initial news articles (may take a few seconds on first load)
- Display a ready message in the terminal
- Automatically update the cache every 15 minutes in the background

## Usage

1. **Select a Company**: Use the dropdown to choose a specific company or "All" for general business news
2. **Filter by Source**: Filter articles by specific news outlets
3. **Sort Articles**: Choose date ascending or descending order
4. **Refresh**: Click the "Refresh" button to force a live update (bypasses cache)
5. **Navigate**: Use pagination controls at the bottom to browse through articles
6. **Read Articles**: Click on any article card to open the full article in a new tab

## News Sources

The application aggregates news from:
- The Standard (Business)
- Capital FM (Business)
- The Kenyan Wall Street
- Soko Directory
- Business Today Kenya
- TechTrendsKE
- Disrupt Africa
- Google News (for company-specific searches)

## Configuration

You can modify the following settings in `app.py`:
- **HOST**: Server hostname (default: `localhost`)
- **PORT**: Server port (default: `8000`)
- **CACHE_EXPIRATION_SECONDS**: Cache duration in seconds (default: 900 = 15 minutes)

## Stopping the Server

Press `Ctrl+C` in the terminal to stop the server.

## Troubleshooting

- **Port already in use**: Change the `PORT` value in `app.py` to a different port (e.g., 8001)
- **No articles showing**: Check your internet connection and ensure the news sources are accessible
- **Import errors**: Make sure all required packages are installed (`pip install requests python-dateutil`)

## License

This project is provided as-is for educational and personal use.

# Stock-Watch
