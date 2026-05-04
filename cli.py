"""
FinSage -- Rich CLI Interface
Interactive terminal-based financial advisor.
"""
import sys
import os

# Fix Windows encoding
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from agent import FinSageAgent

BANNER = r"""
================================================================
    ______ _        _____
   |  ____(_)      / ____|
   | |__   _ _ __ | (___   __ _  __ _  ___
   |  __| | | '_ \ \___ \ / _` |/ _` |/ _ \\
   | |    | | | | |____) | (_| | (_| |  __/
   |_|    |_|_| |_|_____/ \\__,_|\\__, |\\___|
                                  |___/

   AI Financial Advisor for Indian Markets
   Powered by AMFI + NSE/BSE live data
================================================================
"""

def main():
    print(BANNER)
    print("Type 'help' for available commands, 'quit' to exit.\n")

    agent = FinSageAgent()

    while True:
        try:
            query = input("\n> You: ").strip()
            if not query:
                continue
            if query.lower() in ("quit", "exit", "bye", "q"):
                print("\nGoodbye! Happy investing!")
                break

            print("\n[FinSage]:\n")
            response = agent.process_query(query)
            print(response)

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except EOFError:
            break
        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()
