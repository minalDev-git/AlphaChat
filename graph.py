from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from langchain_groq import ChatGroq 
from dotenv import load_dotenv
import sqlite3

load_dotenv()
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

class ChatAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage],add_messages]

def chat_node(state: ChatAgentState)-> ChatAgentState:
    # Take the user query from state
    messages = state["messages"]

    # send the query to llm
    response = llm.invoke(messages)

    # store the AI response back to the state
    return {'messages': [response]}

# Implementing Short-Term Memory using Checkpointers

# we are handling multiple threads for multiple conversations, but sqlite works on only one thread in which it is created
# so the code throws error. that's why we explicitly say check_same_thread=False (same db used in diff threads)
conn = sqlite3.connect("chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)
graph = StateGraph(ChatAgentState)

graph.add_node("chat_node",chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node",END)

chatbot = graph.compile(checkpointer=checkpointer)

# initial_state = {'messages': [HumanMessage(content="What is the capital of India?")]}
# result = workflow.invoke(initial_state, config=config) # type: ignore

# Demo of extracting messages belonging to a particular thread_id
# CONFIG = {"configurable": {"thread_id": '1'}}
# response = chatbot.invoke(
#     {"messages": [HumanMessage(content='Hi, i am Minal')]},
#     config=CONFIG, # type: ignore
# )
# print(chatbot.get_state(config=CONFIG).values['messages']) # type: ignore

# Tells how many unique threads exists in db at this point of time
def retrieve_all_threads():
    all_threads = set()
    # List checkpoints from the database.
    for checkpoint in checkpointer.list(None): # passing None means we need all checkpoints to be fetched regardless of the thread_id
        configurable = checkpoint.config.get("configurable", {})
        thread_id = configurable.get('thread_id')
        if thread_id is not None:
            all_threads.add(thread_id)

    return list(all_threads)
