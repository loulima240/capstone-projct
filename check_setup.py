"""
Checks if your computer has everything it needs to run PadelBuddy.

Run with:  uv run python check_setup.py

It checks the Python version, the main packages, the .env file, the Anthropic API key
and the games data. It also sends one short message to Claude to test the key.

Each line shows OK or FAIL. If something fails, fix the first FAIL and run it again.
"""
import pathlib
import sys

ok = True

def check(label, passed, detail=""):
    global ok
    mark = "OK  " if passed else "FAIL"
    print(f"[{mark}] {label}" + (f"  ->  {detail}" if detail else ""))
    if not passed:
        ok = False
    return passed

print("=" * 60)
print("ENVIRONMENT DIAGNOSTIC - Capstone Project")
print("=" * 60)

# 1. Check Python version
v = sys.version_info
if not check(
    "Python 3.12 or newer",
    v >= (3, 12),
    f"you have {v.major}.{v.minor}.{v.micro}"
):
    print("       run: uv python install 3.12 && uv sync")

# 2. Check required packages
for mod, name in [
    ("anthropic", "anthropic"),
    ("dotenv", "python-dotenv"),
    ("streamlit", "streamlit"),
    ("pydantic", "pydantic")
]:
    try:
        m = __import__(mod, fromlist=["__version__"])
        check(
            f"package {name}",
            True,
            getattr(m, "__version__", "installed")
        )
    except ImportError:
        check(f"package {name}", False, "run 'uv sync'")

# 3. Check .env file
env = pathlib.Path(__file__).parent / ".env"
check(
    ".env file exists",
    env.exists(),
    "copy it from .env.example" if not env.exists() else ""
)

# 4. Check configuration
try:
    from padelbuddy import config
except Exception as e:
    check("padelbuddy/config.py loads", False, str(e))
    sys.exit(1)

# 5. Check API key
key = config.API_KEY

if not key:
    print("       add your Anthropic API key to the .env file")
    print("       using the ANTHROPIC_API_KEY variable")

if check(
    "key read from .env",
    bool(key),
    "ANTHROPIC_API_KEY is empty" if not key else ""
):
    print("       API key successfully loaded (value hidden)")

# 6. Test Anthropic API connection
if key:
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=key)

        response = client.messages.create(
            model=config.MODEL,
            max_tokens=config.MAX_TOKENS,
            messages=[
                {
                    "role": "user",
                    "content": "Reply with just: ready"
                }
            ]
        )

        answer = next(
            (block.text for block in response.content
             if block.type == "text"),
            ""
        )

        check(
            "API call",
            bool(answer),
            f"model {config.MODEL}"
        )

        if answer:
            print(f"       response: {answer.strip()[:60]}")

    except Exception as e:
        check(
            "API call",
            False,
            type(e).__name__ + ": " + str(e)[:120]
        )

# 7. Test the MongoDB connection, when there is one (Week 10: the ping is the whole check)
if config.MONGODB_URI:
    try:
        from padelbuddy import store

        store.database().client.admin.command("ping")
        check("MongoDB connection", True, f"database {config.MONGODB_DATABASE}")
        from padelbuddy import data

        missing = [name for name in data.RAW_TABLES if store.database()[name].estimated_document_count() == 0]
        check("games data in MongoDB", not missing, f"empty: {', '.join(missing)}" if missing else "")
    except Exception as e:
        # If it is a DNS error, the string is wrong. If it is a timeout, add 0.0.0.0/0 under Network Access.
        # If it says bad auth, check the user and password under Database Access.
        check("MongoDB connection", False, type(e).__name__ + ": " + str(e)[:120])
else:
    print("[--  ] MongoDB not set: the games and goals are read from data/")
    found = config.GAMES_FILE.exists()
    if not check("games data in data/", found, "" if found else f"no {config.GAMES_FILE.name}"):
        print("       set MONGODB_URI in .env, or copy the file into data/ (ask the team for one of them)")

print("=" * 60)
print("ALL GOOD" if ok else "SOMETHING IS MISSING - see the FAIL lines above")
print("=" * 60)

