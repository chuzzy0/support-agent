import json
from dotenv import load_dotenv
from openai import OpenAI
from tools import TOOL_REGISTRY, TOOL_SCHEMAS

load_dotenv()
client = OpenAI()

SYSTEM_PROMPT = (
    "You are a customer support agent for Axon Mattresses & Beddings. "
    "Use your tools to look up real orders, verify return eligibility, and create support tickets. "
    "Always check order status and return eligibility BEFORE creating a return ticket. "
    "Never guess order details or override eligibility rules returned by tools. "
    "Quote exact Naira amounts and ticket IDs clearly."
)


def run_support_agent(user_message: str, max_steps: int = 5) -> dict:
    """Executes the OpenAI tool-calling loop until a final response is produced."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    tools_called = []

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            messages=messages,
            tools=TOOL_SCHEMAS,
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return {
                "answer": msg.content,
                "tools_called": tools_called,
            }

        for tc in msg.tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments)
            tools_called.append({"tool": fn_name, "args": fn_args})

            tool_fn = TOOL_REGISTRY.get(fn_name)
            if not tool_fn:
                tool_output = json.dumps({"error": f"Unknown tool: {fn_name}"})
            else:
                try:
                    tool_output = tool_fn(**fn_args)
                except Exception as exc:
                    tool_output = json.dumps({"error": str(exc)})

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": tool_output,
                }
            )

    return {
        "answer": "I reached the maximum tool steps while processing your request. Please contact Axon support.",
        "tools_called": tools_called,
    }


if __name__ == "__main__":
    test_queries = [
        "Hi, can you check the status of order AX-1001 and open a return ticket for me? My mattress has a protector and no stains.",
        "I want to return order AX-1003 because it feels too firm.",
    ]
    for q in test_queries:
        print(f"\nUser: {q}")
        res = run_support_agent(q)
        print("Tools Used:", [t["tool"] for t in res["tools_called"]])
        print("Agent:", res["answer"])
