from agent import run_agent

BANNER = """
╔══════════════════════════════════════╗
║       Stock Research Agent           ║
║  Powered by Claude + Yahoo Finance   ║
╚══════════════════════════════════════╝
Enter a ticker (NVDA), company name (Apple), or ask follow-up questions.
Type 'new' to start a fresh conversation. Type 'quit' to exit.
"""

def main():
    print(BANNER)
    messages = []
    while True:
        query = input("\n> ").strip()
        if not query:
            continue
        if query.lower() in ("quit", "exit", "q"):
            break
        if query.lower() == "new":
            messages = []
            print("Starting new conversation.")
            continue

        print("\nThinking...\n" + "─" * 40)
        report = run_agent(query, messages, verbose=True)
        print("\n" + "═" * 40)
        print(report)
        print("═" * 40)


if __name__ == "__main__":
    main()
