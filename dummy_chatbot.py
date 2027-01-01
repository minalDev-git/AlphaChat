# Implementation of a dummy chatbot
import streamlit as st
from langchain_core.messages import HumanMessage
from graph import chatbot, retrieve_all_threads
import uuid

# we are able to display current set of messages but we are not storing the prev msgs so every new msg overwrites the prev
# That's why we need to store the conversation history.
# we'll create a dict for each message with two keys: role & content
# store this list in a python list

# history = [] on every run of this file, the history is initialized back to null so that why the msgs are not updated.
# Now stramlit has a component that doesn't reset after rerun

# ************************************************** Utility Functions ***************************************
def generate_thread_id():
    return uuid.uuid4()

def reset_chat():
    thread_id = generate_thread_id()
    # store this thread_id in a session
    st.session_state['thread_id'] = thread_id
    # when "New chat" button is pressed
    add_thread(st.session_state['thread_id'])
    # clear the msg history b/c new chat has no msg history yet
    st.session_state['message_history'] = []

# Now we have to add thread_id that is stored in st.session_state into chat_threads list 2 times
# 1st time on page load
# 2nd time whenever we press "New Chat" button

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def load_conversations(thread_id):
    return chatbot.get_state(config={"configurable": {"thread_id": thread_id}}).values.get('messages',[])

# ************************************************** Session Setup *******************************************
# st.session_state -> dict
if "message_history" not in st.session_state:
    st.session_state['message_history'] = []

# Add the thread id in the session
if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

# we now have our past threads in the db
if 'chat_threads' not in st.session_state:
    # we'll first ask the backend, how many threads already exists in the db and we initialize this list with those
    st.session_state['chat_threads'] = retrieve_all_threads()

# on page load
add_thread(st.session_state['thread_id'])

# ************************************************** Sidebar UI **********************************************
st.sidebar.title("LangGraph Chatbot")
st.sidebar.header("My Conversations")

# if new chat button is clicked, a new thread_id is created but it replaces the old one
if st.sidebar.button("New Chat"):
    reset_chat()

# display all the thread_ids
for thread_id in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(str(thread_id)):
        st.session_state['thread_id'] = thread_id
        messages = load_conversations(thread_id)

        temp_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                role='user'
            else:
                role='assitant'
            temp_messages.append({'role':role, 'content': msg.content})

        st.session_state['message_history'] = temp_messages

# ************************************************** Main UI *************************************************

# before displaying the current conversation, we'll display the msg history
for msg in st.session_state['message_history']:
    with st.chat_message(msg['role']):
        st.text(msg['content'])

user_input = st.chat_input("Type here...")
CONFIG = {"configurable": {"thread_id": st.session_state['thread_id']}}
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
                config=CONFIG, # type: ignore
                # stream mode
                stream_mode='messages' # for llm chatbot output we use this mode.
            )
        ) # streamlit provides a component for streaming

    # add the msg to history
    st.session_state['message_history'].append({'role':'assistant','content': ai_message})