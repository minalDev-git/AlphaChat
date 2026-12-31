# Implementation of a dummy chatbot
import streamlit as st
from langchain_core.messages import HumanMessage
from graph import chatbot

# we are able to display current set of messages but we are not storing the prev msgs so every new msg overwrites the prev
# That's why we need to store the conversation history.
# we'll create a dict for each message with two keys: role & content
# store this list in a python list

# history = [] on every run of this file, the history is initialized back to null so that why the msgs are not updated.
# Now stramlit has a component that doesn't reset after rerun

# st.session_state -> dict -> 
if "message_history" not in st.session_state:
    st.session_state['message_history'] = []

def display_history():
    # before displaying the current conversation, we'll display the msg history 
    for msg in st.session_state['message_history']:
        with st.chat_message(msg['role']):
            st.text(msg['content'])

display_history()

user_input = st.chat_input("Type here...")

if user_input:
    # first add the msg to history
    st.session_state['message_history'].append({'role':'user','content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    with st.chat_message('assistant'):
        ai_message = st.write_stream(
             # Implementing streaming in the chatbot
            # .stream method is used which returns a generator object. we can loop through this object and output its content one token at a time.
            message_chunk.content for message_chunk, metadata in chatbot.stream( # type: ignore
                # initial state
                {"messages": [HumanMessage(content=user_input)]},
                # config
                config= {"configurable": {"thread_id": '1'}},
                # stream mode
                stream_mode='messages' # for llm chatbot output we use this mode.
            )
        ) # streamlit provides a component for streaming

    # add the msg to history
    st.session_state['message_history'].append({'role':'assistant','content': ai_message})