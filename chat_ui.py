import streamlit as st
import asyncio
from agent import run_agent_turn

st.set_page_config(page_title="Agentic Dashboard", layout="wide")

# Split the screen: Chat on the left, Dashboard on the right
col1, col2 = st.columns([1, 2])

with col1:
    st.header("Chat with Agent")
    
    # Initialize history
    if "history" not in st.session_state:
        st.session_state.history = []
    if "display_history" not in st.session_state:
        st.session_state.display_history = []
    if "dashboard_generated" not in st.session_state:
        st.session_state.dashboard_generated = False

    # Display chat history
    for msg in st.session_state.display_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Handle input
    if prompt := st.chat_input("Ask for a dashboard "):
        st.session_state.display_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            # run_agent_turn is an async function
            response_text, new_history = asyncio.run(run_agent_turn(prompt, st.session_state.history))
            st.markdown(response_text)
            
            # Update state
            st.session_state.history = new_history
            st.session_state.display_history.append({"role": "assistant", "content": response_text})

with col2:
    st.header("Dashboard View")
    
    import subprocess
    import os
    if os.path.exists("generated_app.py") and st.session_state.dashboard_generated:
        try:
            html_str = subprocess.check_output(
                ["python", "-c", "from generated_app import app; import sys; sys.stdout.write(app.html())"],
                cwd=".",
                text=True,
                encoding="utf-8"
            )
            st.components.v1.html(html_str, height=800, scrolling=True)
        except Exception as e:
            st.warning(f"Failed to render dashboard: {e}")
    else:
        st.info("When the agent finishes generating the code, the dashboard will automatically appear here!")
