from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver # stores in the RAM
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from langchain_groq import ChatGroq 
from dotenv import load_dotenv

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
checkpointer = InMemorySaver()
graph = StateGraph(ChatAgentState)

graph.add_node("chat_node",chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node",END)

chatbot = graph.compile(checkpointer=checkpointer)

# initial_state = {'messages': [HumanMessage(content="What is the capital of India?")]}
# result = workflow.invoke(initial_state, config=config) # type: ignore