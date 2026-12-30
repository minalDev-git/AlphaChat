from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver # stores in the RAM
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage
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

# thread_id = "1"
# config = {"configurable": {"thread_id": thread_id}}

# loop until the user says "exit", "quit" or "bye"
# while True:
#     user_query = input("You: ")

#     if user_query.strip().lower() in ["exit", "quit", "bye"]:
#         break

#     # define a thread using a config before invoking the graph
#     # config = {"configurable": {"thread_id": thread_id}}
#     result = chatbot.invoke(
#         {"messages": [HumanMessage(content=user_query)]},
#         config=config, # type: ignore
#     )

#     # Extract the AIMessage
#     print(f"AI: {result['messages'][-1].content}")

# print(list(workflow.get_state_history(config=config)))# type: ignore