# Agentic Prefab Dashboard

A powerful, agentic AI application that leverages Google's Gemini 3.1 Flash Lite model and FastMCP tools to automatically generate dynamic, interactive dashboards using the `prefab-ui` library based on natural language prompts.

## Features

- **Conversational UI**: A sleek, web-based chat interface built with Streamlit.
- **Autonomous Data Fetching**: Uses DuckDuckGo to search the internet for real-time data to answer your prompts.
- **Generative Dashboards**: Automatically designs and builds a UI using `prefab-ui` components (Pie charts, Line charts, Stat rows, etc.) based on the retrieved data.
- **Seamless Rendering**: The generated dashboard is compiled and injected natively into the Streamlit app right next to your chat!

## Prerequisites

1. Python 3.12+
2. A Gemini API Key from Google AI Studio.

## Setup Instructions

1. Clone or download this repository.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the root directory and add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

## How to Run

To launch the conversational dashboard interface, use Streamlit:

```bash
streamlit run chat_ui.py
```

Try asking it things like:
- *"Check the worldwide population and store in a file. Then, show me a UI dashboard that includes a pie chart for regional distribution, a line chart for population projections, and a row of stats."*
- *"Search for the latest stock prices of Apple, Microsoft, and Google. Show them in a bar chart."*

## Testing Tools (Developer Mode)

If you want to manually test the FastMCP tools (`search_internet`, `save_to_file`, `render_prefab_ui`) in isolation without the Gemini agent, you can use the FastMCP Inspector:

```bash
fastmcp dev inspector server.py
```
