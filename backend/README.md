# Intelligent Web Scraper

An agentic web scraper powered by LangChain that intelligently extracts data from websites into pandas DataFrames using natural language instructions.

## Features

- **🤖 AI-Powered Agent**: Uses LLMs (GPT-4, GPT-3.5, Claude) to understand natural language requests
- **🔍 Smart Navigation**: Autonomously navigates websites to find requested data across multiple pages
- **💬 Interactive CLI**: Continuous conversation loop - the agent keeps working until you're satisfied
- **📊 Data Export**: Automatically exports collected data to pandas DataFrames and CSV files
- **🔧 Configurable**: Supports multiple AI models via environment variables

## Quick Start

### Prerequisites

- Python 3.9 or higher
- OpenAI API key (for GPT models) or Anthropic API key (for Claude models)

### Installation

1. Clone and navigate to the backend directory:
```bash
cd backend
```

2. Run the complete setup:
```bash
make setup
```

This will:
- Create a virtual environment
- Install all dependencies
- Create a `.env` file from the template

3. Configure your API keys:
```bash
# Edit the .env file with your API keys
nano .env
# or
vim .env
```

Add your API key(s):
```env
AI_MODEL=gpt-4  # or gpt-3.5-turbo, claude-3-opus, etc.
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here  # if using Claude
```

4. Activate the virtual environment and run:
```bash
source venv/bin/activate
make run
```

## Usage

Once running, the scraper provides an interactive CLI where you can:

1. **Provide a URL**: Tell the agent which website to scrape
2. **Describe your data needs**: Explain what information you want in natural language
3. **Let the agent work**: It will navigate, extract, and collect data autonomously
4. **Review and refine**: The agent will ask follow-up questions and continue until you're satisfied
5. **Export results**: Data is automatically saved to CSV and can be loaded as a pandas DataFrame

### Example Session

```
🤖 Intelligent Web Scraper
Using model: gpt-4
--------------------------------------------------

👤 You: Go to https://example-shop.com and find all product names and prices

🤖 Assistant: I'll fetch that page and extract the product information for you...
[Agent navigates, extracts data, potentially visits multiple pages]

👤 You: Can you also get the product descriptions?

🤖 Assistant: Of course! Let me extract the descriptions as well...
[Agent continues extraction]

👤 You: Perfect, export that to a CSV

🤖 Assistant: Data exported to scraped_data.csv
Shape: (45, 3)
```

## Available Commands

```bash
make help        # Show all available commands
make setup       # Complete initial setup
make run         # Run the scraper
make test        # Run tests
make lint        # Run code quality checks
make format      # Format code with black
make clean       # Clean up temporary files
```

## Project Structure

```
backend/
├── packages/
│   └── scraper/
│       └── main.py       # Main application entry point
├── pyproject.toml        # Project configuration and dependencies
├── Makefile              # Project automation commands
├── .env.example          # Environment variables template
├── .env                  # Your API keys (create from .env.example)
└── README.md             # This file
```

## Configuration

The scraper supports multiple AI models. Set the `AI_MODEL` environment variable in your `.env` file:

- **OpenAI Models**: `gpt-4`, `gpt-4-turbo-preview`, `gpt-3.5-turbo`
- **Anthropic Models**: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`

Default: `gpt-4`

## Development

### Install development dependencies:
```bash
make install-dev
```

### Run code quality checks:
```bash
make check  # Runs both lint and test
```

### Format code:
```bash
make format
```

## Agent Capabilities

The scraper agent has access to these tools:

- **fetch_page**: Load any URL
- **get_page_content**: Extract text content from the current page
- **extract_data**: Extract structured data using CSS selectors
- **find_links**: Discover links for navigation
- **navigate_to_link**: Follow links to new pages
- **export_to_dataframe**: Export collected data to CSV
- **clear_data**: Reset collected data
- **get_status**: Check current scraping progress

## Future Enhancements

- Stream results to a Next.js frontend (planned)
- Support for JavaScript-rendered pages
- Advanced data transformation pipelines
- Scheduled scraping jobs
- API endpoint for programmatic access

## Troubleshooting

### API Key Issues
- Ensure your API keys are correctly set in the `.env` file
- Check that you're using the right key for your chosen model

### Installation Issues
- Make sure you have Python 3.9+ installed
- Try running `make clean` followed by `make setup`

### Scraping Issues
- Some websites may block automated requests
- The agent will automatically retry and adapt its approach
- For JavaScript-heavy sites, additional tools may be needed

## License

MIT