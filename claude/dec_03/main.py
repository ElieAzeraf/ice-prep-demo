import os

from dotenv import load_dotenv

load_dotenv()


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set. Add it to the .env file.")
    print("ANTHROPIC_API_KEY loaded.")


if __name__ == "__main__":
    main()
