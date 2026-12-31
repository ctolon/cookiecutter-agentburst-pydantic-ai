"""Graph flows: steps in an order that code decides. See docs/graph-flows.md."""

#% if cookiecutter.flow_engine != "langgraph"
from agentburst.agent_runtime.flows.base import Flows, Rejected, StepFailed
from agentburst.agent_runtime.flows.pydantic_graph import Flow
from agentburst.agent_runtime.flows.steps import Steps
{{ "" }}
__all__ = ["Flow", "Flows", "Rejected", "StepFailed", "Steps"]
#% else
from agentburst.agent_runtime.flows.base import Flows, Rejected, StepFailed
from agentburst.agent_runtime.flows.langgraph import Flow, steps
{{ "" }}
__all__ = ["Flow", "Flows", "Rejected", "StepFailed", "steps"]
#% endif
