import argparse

from aegis.agent.core import AegisAgent

def main():
    parser = argparse.ArgumentParser(description="Run the local Aegis assistant.")
    parser.add_argument(
        "--web-search",
        action="store_true",
        help="Enable optional external web search.",
    )
    args = parser.parse_args()

    agent = AegisAgent(enable_web_search=args.web_search)
    print("Aegis is online! Type 'exit' to quit.\n")
    if args.web_search:
        print("Optional web search is enabled. Search queries leave this device.\n")

    while True:
        prompt = input("You: ").strip()

        if prompt.lower()=="exit":
            break

        if not prompt:
            continue

        response = agent.run(prompt)
        print(f"\nAegis: {response}\n")

if __name__=="__main__":
    main()
