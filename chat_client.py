import requests

from src.utils.logger import logging

BASE_URL = "http://127.0.0.1:8000"


def main() -> None:
    logging.info("Backend is running.")
    logging.info("Type your message and press Enter.")
    logging.info("Type 'exit' to quit.")
    print("Backend is running.")
    print("Type your message and press Enter.")
    print("Type 'exit' to quit.")
    print()

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() == "exit":
            break

        try:
            response = requests.post(
                f"{BASE_URL}/chat",
                json={"input": user_input},
                timeout=90,
            )
            response.raise_for_status()
            payload = response.json()
            bot_text = str(payload.get("response", ""))
            logging.info("Bot: %s", bot_text)
            print(f"Bot: {bot_text}")
        except Exception as exc:
            logging.error("Bot error: %s", exc)
            print(f"Bot: ERROR: {exc}")

        print()


if __name__ == "__main__":
    main()
