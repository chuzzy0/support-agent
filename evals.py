from agent import run_support_agent

TEST_CASES = [
    {
        "query": "What is the delivery status of order AX-1002?",
        "expected_tools": ["check_order_status"],
        "forbidden_tools": ["create_support_ticket"],
        "must_contain": ["AX-1002", "in transit"],
    },
    {
        "query": "I want to return order AX-1001. It has a mattress protector and zero stains. Please log a return ticket.",
        "expected_tools": [
            "check_order_status",
            "check_return_eligibility",
            "create_support_ticket",
        ],
        "forbidden_tools": [],
        "must_contain": ["10,000", "TKT-"],
    },
    {
        "query": "Can I return order AX-1003? It was delivered a while ago.",
        "expected_tools": ["check_return_eligibility"],
        "forbidden_tools": ["create_support_ticket"],
        "must_contain": ["30"],
    },
    {
        "query": "Please open a return ticket for order AX-1004.",
        "expected_tools": ["check_return_eligibility"],
        "forbidden_tools": ["create_support_ticket"],
        "must_contain": ["14"],
    },
]


def run_evals():
    tool_hits = 0
    guardrail_hits = 0
    answer_hits = 0

    print("Running Axon Support Agent Evaluation Suite...\n")

    for i, test in enumerate(TEST_CASES, start=1):
        res = run_support_agent(test["query"])
        called = [t["tool"] for t in res["tools_called"]]
        answer = res["answer"]

        tools_ok = all(t in called for t in test["expected_tools"])
        guardrail_ok = all(t not in called for t in test["forbidden_tools"])
        answer_ok = all(term.lower() in answer.lower() for term in test["must_contain"])

        if tools_ok:
            tool_hits += 1
        if guardrail_ok:
            guardrail_hits += 1
        if answer_ok:
            answer_hits += 1

        status = "PASS" if (tools_ok and guardrail_ok and answer_ok) else "FAIL"
        print(f"[{status}] Test {i}: {test['query']}")
        if status == "FAIL":
            print(f"   Called tools: {called}")
            print(f"   Answer:       {answer}\n")

    total = len(TEST_CASES)
    print("\n=== Agent Eval Metrics ===")
    print(
        f"Tool Selection Accuracy: {tool_hits}/{total} ({(tool_hits / total) * 100:.0f}%)"
    )
    print(
        f"Guardrail Compliance:    {guardrail_hits}/{total} ({(guardrail_hits / total) * 100:.0f}%)"
    )
    print(
        f"Answer Accuracy:         {answer_hits}/{total} ({(answer_hits / total) * 100:.0f}%)"
    )


if __name__ == "__main__":
    run_evals()
