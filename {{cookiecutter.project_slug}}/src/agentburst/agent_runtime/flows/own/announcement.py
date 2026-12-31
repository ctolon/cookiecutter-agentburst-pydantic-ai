#% if cookiecutter.flow_engine != "langgraph"
"""An example: the model writes, code decides what follows, the user approves, and it is sent once. Copy this file, then delete it."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_graph import BaseNode, End, GraphRunContext

from agentburst.agent_runtime.flows import Flow, Flows, Rejected, Steps


class Message(BaseModel):
    to: str = Field(description="E-mail address of the person")
    text: str = Field(description="What they should read")


@dataclass
class State:
    message: Message | None = None


Ctx = GraphRunContext[State, Steps]


@dataclass
class Write(BaseNode[State, Steps, str]):
    async def run(self, ctx: Ctx) -> Send | Refuse:
        message: Message = await ctx.deps.ask(f"Write the message this request asks for: {ctx.deps.request}", Message)
        ctx.state.message = message
        return Send() if len(message.text) <= 1000 else Refuse("The message would be too long.")


@dataclass
class Send(BaseNode[State, Steps, str]):
    async def run(self, ctx: Ctx) -> End[str] | Refuse:
        message = ctx.state.message
        if message is None:
            return Refuse("There is no message.")
        try:
            sent = await ctx.deps.call("send_message", to=message.to, text=message.text)
        except Rejected:
            return Refuse("You did not approve it.")
        return End(f"Sent to {message.to}. Reference: {sent['reference']}")


@dataclass
class Refuse(BaseNode[State, Steps, str]):
    why: str

    async def run(self, ctx: Ctx) -> End[str]:
        return End(f"Nothing was sent. {self.why}")


def register(flows: Flows) -> None:
    flows.add(
        Flow(
            "announce", "Write a message to somebody and send it once the user has approved it. `request` says to whom and about what.",
            start=Write, steps=[Write, Send, Refuse], state=State, uses=("send_message",),
        )
    )  # fmt: skip
#% else
"""An example: the model writes, code decides what follows, the user approves, and it is sent once. Copy this file, then delete it."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import START, StateGraph
from pydantic import BaseModel, Field

from agentburst.agent_runtime.flows import Flow, Flows, Rejected, steps


class Message(BaseModel):
    to: str = Field(description="E-mail address of the person")
    text: str = Field(description="What they should read")


class State(TypedDict, total=False):
    request: str
    answer: str
    to: str
    text: str
    why: str


async def write(state: State) -> dict[str, Any]:
    message = await steps().ask(f"Write the message this request asks for: {state.get('request')}", Message)
    return message.model_dump()


def fits(state: State) -> Literal["send", "refuse"]:
    return "send" if len(state.get("text", "")) <= 1000 else "refuse"


async def send(state: State) -> dict[str, Any]:
    to = state.get("to", "")
    try:
        sent = await steps().call("send_message", to=to, text=state.get("text", ""))
    except Rejected:
        return {"why": "You did not approve it."}
    return {"answer": f"Sent to {to}. Reference: {sent['reference']}"}


def sent(state: State) -> Literal["refuse", "__end__"]:
    return "refuse" if state.get("why") else "__end__"


async def refuse(state: State) -> dict[str, Any]:
    return {"answer": f"Nothing was sent. {state.get('why', 'The message would be too long.')}"}


def register(flows: Flows) -> None:
    graph = StateGraph(State)
    graph.add_node("write", write)
    graph.add_node("send", send)
    graph.add_node("refuse", refuse)
    graph.add_edge(START, "write")
    graph.add_conditional_edges("write", fits)
    graph.add_conditional_edges("send", sent)
    graph.set_finish_point("refuse")
    flows.add(
        Flow("announce", "Write a message to somebody and send it once the user has approved it. `request` says to whom and about what.", graph, uses=("send_message",))
    )
#% endif
