import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from google import genai
from google.genai import types
import streamlit as st

def mcp_schema_to_gemini_schema(mcp_schema):
    properties = {}
    if "properties" in mcp_schema:
        for key, prop in mcp_schema["properties"].items():
            properties[key] = types.Schema(
                type=prop.get("type", "STRING").upper(),
                description=prop.get("description", "")
            )
            
    return types.Schema(
        type="OBJECT",
        properties=properties,
        required=mcp_schema.get("required", [])
    )

async def run_agent_turn(prompt: str, history: list = None):
    if not os.getenv("GEMINI_API_KEY"):
        return "Error: GEMINI_API_KEY environment variable is not set. Please create a .env file.", history

    client = genai.Client()
    
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        env=os.environ.copy()
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            tools_response = await session.list_tools()
            
            gemini_tools = []
            tool_declarations = []
            
            for t in tools_response.tools:
                gemini_schema = mcp_schema_to_gemini_schema(t.inputSchema)
                func_decl = types.FunctionDeclaration(
                    name=t.name,
                    description=t.description,
                    parameters=gemini_schema
                )
                tool_declarations.append(func_decl)
                
            if tool_declarations:
                gemini_tools.append(types.Tool(function_declarations=tool_declarations))

            system_instruction = (
                "You are an agentic application. Use the provided tools to fulfill the user's request.\n"
                "When asked to show visual representation using prefab UI, use the `render_prefab_ui` tool.\n"
                "You MUST provide the `spec_json` argument as a valid JSON string matching this exact structure:\n"
                "{\n"
                "  \"template\": \"dashboard\",\n"
                "  \"params\": {\n"
                "    \"title\": \"<app title>\",\n"
                "    \"tabs\": [\n"
                "      { \"name\": \"<tab label>\", \"widgets\": [ ... ] }\n"
                "    ]\n"
                "  }\n"
                "}\n\n"
                "Each tab's widgets is an ORDERED list. Each widget is one of:\n"
                "  {\"kind\": \"stat_row\", \"items\": [{\"label\": \"...\", \"value\": \"...\", \"sub\": \"...\"}, ...]}\n"
                "  {\"kind\": \"stat\", \"label\": \"<small label>\", \"value\": \"<big text>\", \"sub\": \"<optional caption>\"}\n"
                "  {\"kind\": \"badges\", \"items\": [{\"label\": \"...\", \"variant\": \"default|success|warning|destructive\"}]}\n"
                "  {\"kind\": \"checklist\", \"title\": \"<optional>\", \"items\": [{\"label\": \"...\"}]}\n"
                "  {\"kind\": \"progress_list\", \"title\": \"<optional>\", \"items\": [{\"label\": \"...\", \"value\": 0..100}]}\n"
                "  {\"kind\": \"ring\", \"label\": \"<optional>\", \"value\": 0..100, \"suffix\": \"%\"}\n"
                "  {\"kind\": \"pie\", \"title\": \"<optional>\", \"data\": [{\"name\": \"...\", \"value\": <number>}]}\n"
                "  {\"kind\": \"bar\", \"title\": \"<optional>\", \"data\": [{\"x\": \"...\", \"y\": <number>}], \"x_key\": \"x\", \"y_keys\": [\"y\"]}\n"
                "  {\"kind\": \"line\", \"title\": \"<optional>\", \"data\": [...], \"x_key\": \"x\", \"y_keys\": [\"y\"] }\n"
                "  {\"kind\": \"sparkline\", \"title\": \"<optional>\", \"values\": [<number>, ...]}\n"
                "  {\"kind\": \"table\", \"title\": \"<optional>\", \"columns\": [\"Col A\", ...], \"rows\": [[\"v1\",\"v2\"], ...]}\n"
                "  {\"kind\": \"text\", \"heading\": \"<optional>\", \"body\": \"<optional>\", \"level\": \"h1|h2|h3\"}\n\n"
                "Guidelines for cool UIs:\n"
                "- Prefer using `stat_row` over multiple individual `stat` widgets to create a top row of premium cards for key metrics.\n"
                "- Aggressively use `pie` charts for regional distributions or categories.\n"
                "- Aggressively use `line` charts for projections and historical trends.\n"
                "Invent realistic-looking sample data based on the results from the internet search.\n"
                "Always provide a helpful final response after executing the tools."
            )

            chat = client.chats.create(
                model="gemini-3.1-flash-lite-preview",
                config=types.GenerateContentConfig(
                    tools=gemini_tools if gemini_tools else None,
                    temperature=0.0,
                    system_instruction=system_instruction
                ),
                history=history if history else []
            )

            # To display tool execution in Streamlit natively:
            with st.status("Agent is thinking...", expanded=True) as status:
                response = chat.send_message(prompt)
                
                while True:
                    if response.function_calls:
                        for function_call in response.function_calls:
                            st.write(f"⚙️ Running tool: `{function_call.name}`")
                            if function_call.name == "render_prefab_ui":
                                st.session_state.dashboard_generated = True
                            try:
                                tool_result = await session.call_tool(
                                    function_call.name, 
                                    arguments=function_call.args
                                )
                                result_text = ""
                                for content in tool_result.content:
                                    if content.type == "text":
                                        result_text += content.text
                            except Exception as e:
                                result_text = f"Error: {e}"
                            
                            response = chat.send_message(
                                types.Part.from_function_response(
                                    name=function_call.name,
                                    response={"result": result_text}
                                )
                            )
                    else:
                        status.update(label="Done!", state="complete", expanded=False)
                        
                        # Return final text and updated history
                        # chat.get_history() gets the full types.Content array
                        updated_history = chat.get_history()
                        return response.text, updated_history
