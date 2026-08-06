# LLM Agents and Tool Use

## Layman Explanation
An LLM agent is like giving a smart assistant not just a phone to talk on, but also a set of tools — a calculator, a web browser, a calendar — and letting them decide which tool to pick up and use to actually get a task done, checking the result before deciding what to do next. Instead of only answering in words, it can act, observe what happened, and adjust its plan.

## Technical Explanation
An LLM agent is a system in which a language model doesn't just produce a single text response, but iteratively decides which actions to take — including calling external **tools** (functions, APIs, code execution, web search, database queries) — observes the results, and uses those results to inform its next decision, repeating until it determines the task is complete. This is commonly called **tool use** or **function calling**: the model is given a set of tool definitions (name, description, and expected input schema) and, rather than answering directly, can emit a structured request to invoke one, which the surrounding application executes and feeds back as an observation.

A widely used agentic pattern is **ReAct** (Reasoning + Acting), where the model interleaves explicit reasoning steps ("I should look up X") with actions (calling a tool) and observations (the tool's result), forming a loop: reason → act → observe → reason again, until a final answer is produced. This lets an LLM overcome inherent limitations of relying purely on its own generation — for example, using a calculator tool for arithmetic instead of computing it (unreliably) via next-token prediction, or using a search/retrieval tool to access current or proprietary information outside its training data. Multi-step agents typically maintain some form of memory or scratchpad of prior reasoning/actions across the loop, and more complex systems may involve multiple specialized agents coordinating (multi-agent systems) or a planning step that decomposes a complex goal into subtasks before execution begins. Because agents can take real actions with real side effects (sending emails, executing code, making purchases), reliability, error handling, and safety guardrails around tool use become significantly more important than in a single-turn question-answering setting.

## Key Terms
- **Tool / function calling**: an LLM's capability to emit a structured request to invoke an external function or API, rather than only generating natural-language text.
- **ReAct (Reasoning + Acting)**: an agent pattern interleaving explicit reasoning steps with tool-use actions and observations in a loop.
- **Observation**: the result returned from a tool call, fed back into the agent's context to inform its next decision.
- **Agent loop**: the repeated cycle of reasoning, acting (via tools), and observing that continues until an agent determines its task is complete.
- **Scratchpad / memory**: the accumulated record of an agent's prior reasoning, actions, and observations within (or across) a task.

## Common Misconceptions
- "An LLM agent is fundamentally a different kind of model from a regular chat LLM." The same underlying language model is used; what differs is the surrounding system that gives it tool definitions, executes its requested actions, and feeds results back — the model itself is not architecturally special.
- "Giving an agent more tools always makes it more capable and reliable." Too many overlapping or poorly described tools can confuse the model about which to select, increasing errors; tool sets are usually curated and clearly documented, not maximized.
- "Agents can be trusted to run autonomously without any oversight since they reason step by step." Visible reasoning does not guarantee correct or safe actions — agents can still select wrong tools, misinterpret results, or take harmful actions, which is why guardrails, permission checks, and human review are standard for consequential agent actions.
