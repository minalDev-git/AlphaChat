from __future__ import annotations

import base64
import uuid
import re
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage
import streamlit as st
from graph import chatbot, retrieve_all_threads

st.set_page_config(
    page_title="AlphaChat",
    page_icon=":material/near_me:",
    layout="wide",
)

# ************************************************** Utility Functions ***************************************

# for each new thread we'll store the chats belonging to this particular thread, in a list
# {chat_id: [chat 1, chat 2, ...etc]}
def create_chat() -> str:
    chat_id = uuid.uuid4().hex
    # store this thread_id in a session
    st.session_state.chats[chat_id] = []
    return chat_id

# when "New chat" button is pressed
def new_chat() -> None:
    if st.session_state.chats[st.session_state.active_chat_id]:
        # the active chat will be this new chat now
        st.session_state.active_chat_id = create_chat()


def open_chat(chat_id: str) -> None:
    st.session_state.active_chat_id = chat_id

def load_saved_chats() -> dict[str, list[dict[str, str]]]:
    saved_chats: dict[str, list[dict[str, str]]] = {}

    for chat_id in retrieve_all_threads():
        config = {"configurable": {"thread_id": chat_id}}
        state = chatbot.get_state(config) # type: ignore
        raw_messages = state.values.get("messages", [])

        formatted_messages = []
        for msg in raw_messages:
            if isinstance(msg, HumanMessage):
                formatted_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage) and msg.content:
                formatted_messages.append({"role": "assistant", "content": msg.content})

        saved_chats[chat_id] = formatted_messages

    return saved_chats

# removes the chat history and then creates a new chat
def clear_all_chats() -> None:
    st.session_state.chats = {}
    st.session_state.active_chat_id = create_chat()

# we have to add thread_id that is stored in st.session_state into chats dict 2 times
# 1st time on page load
# 2nd time whenever we press "New Chat" button

# ************************************************** Session Setup *******************************************
if "chats" not in st.session_state:
    st.session_state.chats = load_saved_chats()
    st.session_state.active_chat_id = create_chat()
if "active_chat_id" not in st.session_state:
    st.session_state.active_chat_id = create_chat()
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "AlphaChat demo"

chats: dict[str, list[dict[str, str]]] = st.session_state.chats
active_chat_id: str = st.session_state.active_chat_id
messages = chats.setdefault(active_chat_id, [])

# ************************************************** Sidebar UI **********************************************
with st.sidebar:
    st.markdown("## :material/near_me: AlphaChat")
    st.caption("A calm space to think out loud")
    st.button(
        "New chat",
        icon=":material/edit_square:",
        width="stretch",
        on_click=new_chat,
        key="new_chat",
    )

# before displaying the current conversation, we'll display the msg history
    st.markdown("#### Recent chats")
    recent_chats = [
        (chat_id, chat_messages)
        for chat_id, chat_messages in list(chats.items())
        if chat_messages
    ]
    if recent_chats:
        with st.container(gap=None):
            for chat_id, chat_messages in recent_chats:
                title = chat_messages[0]["content"].replace("\n", " ")
                title = title[:36] + ("…" if len(title) > 36 else "")
                st.button(
                    f"**{title}**" if chat_id == active_chat_id else title,
                    type="tertiary",
                    icon=":material/chat_bubble_outline:",
                    width="stretch",
                    key=f"open_chat_{chat_id}",
                    on_click=open_chat,
                    args=(chat_id,),
                )
    else:
        st.caption("Your recent conversations will appear here.")

    with st.expander("Model and settings", icon=":material/tune:"):
        st.selectbox(
            "Model",
            ["AlphaChat demo", "Model option 2", "Model option 3"],
            key="selected_model",
            help="Demo options only. No model is connected yet.",
        )
        st.caption("Switch between light and dark appearance in Streamlit Settings.")
        st.button(
            "Clear chat history",
            icon=":material/delete_sweep:",
            width="stretch",
            on_click=clear_all_chats,
            key="clear_chat_history",
        )

# ************************************************** Main UI *************************************************
# Fixed, low-opacity watermark stays in the chat canvas while messages scroll.
WATERMARK_TEMPLATE = """
<style>
  .alphachat-watermark {
    position: fixed;
    z-index: 1;
    pointer-events: none;
    user-select: none;
    left: calc(50% + 10rem);   /* shifted right to clear the sidebar */
    top: 45%;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;    /* logo above the "AlphaChat" text */
    align-items: center;
    gap: 0.6rem;
    white-space: nowrap;
  }
  .alphachat-watermark img {
    width: 6rem;
    height: 6rem;
    opacity: 0.15;
  }
  .alphachat-watermark span {
    font-size: clamp(1.8rem, 4vw, 3.2rem);
    font-weight: 600;
    letter-spacing: -0.06em;
    color: #9aa0aa;
    opacity: 0.18;
  }
  @media (max-width: 700px) {
    .alphachat-watermark { left: 50%; }
    .alphachat-watermark img { width: 4rem; height: 4rem; }
  }
</style>
<div class="alphachat-watermark" aria-hidden="true">
  <img src="__LOGO__" alt="">
  <span>AlphaChat</span>
</div>
"""


@st.cache_data
def load_logo_data_uri() -> str | None:
    svg_path = Path(__file__).parent / "assets" / "alphachat-logo.svg"
    if not svg_path.exists():
        return None
    svg = svg_path.read_text(encoding="utf-8")
    # An <img> needs a clean SVG: drop the XML prolog and any comments.
    svg = re.sub(r"<\?xml.*?\?>|<!--.*?-->", "", svg, flags=re.S).strip()
    match = re.search(r"<svg\b[^>]*>", svg)
    if not match:
        return None
    root = match.group(0)
    new_root = root
    if "xmlns=" not in root:
        new_root = new_root.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    # Without a viewBox the SVG can't scale: it stays 1024x1024 and the CSS
    # width/height only crops its top-left corner (you see an empty box).
    if "viewBox" not in root:
        w = re.search(r'\bwidth="([\d.]+)', root)
        h = re.search(r'\bheight="([\d.]+)', root)
        if w and h:
            new_root = new_root.replace("<svg", f'<svg viewBox="0 0 {w.group(1)} {h.group(1)}"', 1)
    svg = svg.replace(root, new_root, 1)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def render_watermark() -> None:
    data_uri = load_logo_data_uri()
    if data_uri:
        st.html(WATERMARK_TEMPLATE.replace("__LOGO__", data_uri))


render_watermark()

st.title("AlphaChat", anchor=False)
st.caption("Frontend preview · responses are placeholders")

if not messages:
    st.markdown("### What would you like to explore?")
    st.caption("Start a conversation below. Your messages stay in this browser session.")

for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Message AlphaChat…"):
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message('assistant'):
            ai_message = st.write_stream(
                 # Implementing streaming in the chatbot
                # .stream method is used which returns a generator object. we can loop through this object and output its content one token at a time.
                message_chunk.content for message_chunk, metadata in chatbot.stream( # type: ignore
                    # initial state
                    {"messages": [HumanMessage(content=prompt)]},
                    # config
                    config={"configurable": {"thread_id": active_chat_id}},
                    # stream mode
                    stream_mode='messages' # for llm chatbot output we use this mode.
                )
            ) # streamlit provides a component for streaming
    messages.append({"role": "assistant", "content": ai_message}) # type: ignore

    # Move the active conversation to the top of the recent list.
    chats[active_chat_id] = chats.pop(active_chat_id)
    st.rerun()