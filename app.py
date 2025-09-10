import streamlit as st
import os
from groq import Groq

# Use ALL_CAPS for constants
WRITERS = {
    "Anna": "Specializes in creating well-structured and clear arguments. Anna is perfect for detailed research papers where accuracy, synthesizing complex information, and proper citation are essential.",
    "Gunther": "A rigorous researcher who builds strong, evidence-based arguments. Gunther is the ideal choice for in-depth analysis, data-driven reports, and papers requiring critical thinking.",
    "Joseph": "Excels at writing that is both persuasive and easy to read. Joseph is a great choice for crafting engaging argumentative essays, literature reviews, and papers where an eloquent style is important."
}

# --- Client Initialization ---
try:
    api_key = st.secrets["GROQ_API_KEY"]
    client = Groq(api_key=api_key)
except (KeyError, AttributeError, FileNotFoundError):
    st.error("Groq API Key not found. Please set it in st.secrets.")
    st.stop()

# --- App Title ---
st.title('Manning Academic Research Institute ✍️')
st.caption("Generate an initial draft, then chat to refine it.")

# --- Session State Initialization ---
# This now controls the entire app flow
if "generation_done" not in st.session_state:
    st.session_state.generation_done = False
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- STAGE 1: Initial Generation Form ---
if not st.session_state.generation_done:
    st.header("1. Provide Initial Details")

    chosen_writer = st.selectbox("Select your preferred academic writer.", tuple(WRITERS.keys()), index=None)
    paper_title = st.text_input("Input your paper's title.")
    context = st.text_area("Add any relevant information (e.g., notes, sources).", height=200)
    query = st.text_area("Enter your specific request for the initial draft.")

    if st.button("Generate Initial Response", type="primary"):
        if not all([chosen_writer, paper_title, context, query]):
            st.warning("Please fill out all fields before generating.")
        else:
            with st.spinner(f"{chosen_writer} is drafting your response..."):
                try:
                    # Store the system prompt for later use in the chat
                    st.session_state.system_prompt = f"You are {chosen_writer}. {WRITERS.get(chosen_writer)}"
                    
                    # Construct the initial user prompt from the form
                    user_prompt = f"""
My paper's title is: "{paper_title}"
Here is some context/additional info:
{context}
My specific request is:
{query}
"""
                    # Make the first API call
                    response = client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=[
                            {"role": "system", "content": st.session_state.system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                    )
                    initial_response = response.choices[0].message.content

                    # Save the initial exchange to the chat history
                    st.session_state.messages.append({"role": "user", "content": query}) # Keep the user message clean
                    st.session_state.messages.append({"role": "assistant", "content": initial_response})
                    
                    # Set the flag to switch to the chat view
                    st.session_state.generation_done = True
                    st.rerun()

                except Exception as e:
                    st.error(f"An error occurred: {e}")

# --- STAGE 2: Conversational Chat Interface ---
else:
    st.header(f"2. Chat with your writer to refine the text")

    # Display the entire chat history, including the initial generation
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Get new user input
    if prompt := st.chat_input("Ask a follow-up question..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Prepare the full message payload for the API
        api_messages = [
            {"role": "system", "content": st.session_state.system_prompt},
            *st.session_state.messages
        ]

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=api_messages,
                    )
                    full_response = response.choices[0].message.content
                    st.markdown(full_response)
                    st.session_state.messages.append({"role": "assistant", "content": full_response})
                except Exception as e:
                    st.error(f"An error occurred: {e}")
