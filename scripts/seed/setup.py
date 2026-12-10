"""Sets up the getting-started sample shop: its records and its Redis Iris services.

    python scripts/seed/setup.py             # every step below, in order
    python scripts/seed/setup.py data        # only the shop records
    python scripts/seed/setup.py services    # only the four Iris services
    python scripts/seed/setup.py router      # only one service: memory, playbook, gateway, or router
    python scripts/seed/setup.py intents     # only the Intent Router intents
    python scripts/seed/setup.py faqs        # only the Agent Playbooks FAQs
    python scripts/seed/setup.py skills      # only the Agent Playbooks Skills

    python scripts/seed/setup.py check       # which values are set and which are missing
    python scripts/seed/setup.py databases   # the databases of your Redis Cloud account
    python scripts/seed/setup.py set SHOP_DATABASE_ID 12345678   # writes one setting to .env

What each step does:

    data      Writes the records in data/shop-data.json (products, customers,
              orders, order lines, shipments) to your database as JSON documents, at keys
              such as shop:product:10000. Needs REDIS_URL in .env.
    services  Creates Agent Memory, a playbook, a Gateway with a Context
              Surface over the shop's records, and a Router, with the iris
              CLI. Each command is printed before it runs. The CLI creates one
              API key per service and writes the service's values to .env.
              Needs SHOP_DATABASE_ID in .env and your two Redis Cloud keys in
              .env.cloud. The services are named shop-agent-memory,
              shop-playbook, shop-gateway and shop-router. Set SHOP_NAME_PREFIX
              in .env to use another first word than "shop".
    intents   Defines the four intents in data/iris/intents.json on the
              Router, each with its examples and its target.
    faqs      Creates the FAQs in data/iris/faqs/ on the playbook and
              publishes them.
    skills    Creates the Skills in data/iris/skills/ on the playbook and
              publishes them.

    memory, playbook, gateway, router
              Creates that one service, with the same command the services
              step runs for it.

Every step can run again safely: records and intents are replaced, an FAQ or a
Skill that did not change is left as it is, and a service whose values are
already in .env is not created again. For a playbook that already exists, the
playbook step sets its two minimum scores again.

The other commands create nothing. `check` reports each value as set or
missing and never prints a value, so its output is safe to share. `databases`
lists the databases of your account with their IDs, which is where the value
of SHOP_DATABASE_ID comes from. `set` writes SHOP_DATABASE_ID or
SHOP_NAME_PREFIX to .env without showing the rest of the file, so a coding
agent can record your choices without opening the file that holds your keys.

The Redis Cloud keys in .env.cloud are passed only to the iris commands of the
services step. They are never written to .env, so the scripts that play the
agent (scripts/ask.py, scripts/try_memory.py) never receive them.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

# The kit's folder: this file is at scripts/seed/setup.py inside it.
KIT = Path(__file__).resolve().parents[2]
ENV_FILE = KIT / ".env"
CLOUD_ENV_FILE = KIT / ".env.cloud"
STEPS = ("data", "services", "intents", "faqs", "skills")
# One step per service, for a reader who needs only some of them. `services` runs all four.
SERVICE_STEPS = ("memory", "playbook", "gateway", "router")
HELPERS = ("check", "databases")
# The two values of .env that are not secrets. `set` writes only these.
SETTINGS = ("SHOP_DATABASE_ID", "SHOP_NAME_PREFIX")

SHOP_DATA = "data/shop-data.json"
DATA_MODEL = "data/iris/context-surface.json"
INTENTS = "data/iris/intents.json"
FAQS = "data/iris/faqs"
SKILLS = "data/iris/skills"
# The prefix on every tool of the Context Surface. scripts/ask.py calls the tools by this name.
SURFACE_NAMESPACE = "shop"


def read_env(path: Path) -> dict[str, str]:
    """Returns the KEY=value lines of a dotenv file."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("'\"")
    return values


def load_env() -> None:
    """Reads .env into the environment. Values in .env win, so a step sees what an earlier step wrote."""
    os.environ.update(read_env(ENV_FILE))


def is_filled(value: str | None) -> bool:
    """True for a real value, false for an empty one or one that still holds a <placeholder>."""
    return bool(value) and not re.search(r"<[a-z][a-z-]*>", value)


def is_set(name: str) -> bool:
    return is_filled(os.environ.get(name))


def require(*names: str, where: str = ".env") -> None:
    missing = [name for name in names if not is_set(name)]
    if missing:
        sys.exit(f"Missing in {where}: {', '.join(missing)}")


def service_names() -> dict[str, str]:
    """The names of the four services: shop-agent-memory and so on, or with SHOP_NAME_PREFIX in place of "shop"."""
    prefix = os.environ.get("SHOP_NAME_PREFIX") or "shop"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", prefix):
        sys.exit("SHOP_NAME_PREFIX in .env can hold lowercase letters, digits, and hyphens only.")
    return {
        "memory": f"{prefix}-agent-memory",
        "playbook": f"{prefix}-playbook",
        "gateway": f"{prefix}-gateway",
        "router": f"{prefix}-router",
    }


def iris(*arguments: str, env: dict[str, str] | None = None, capture: bool = False) -> str:
    """Prints and runs one iris CLI command, and stops the script if it fails."""
    executable = shutil.which("iris")
    if not executable:
        sys.exit("The iris CLI is not on your PATH. Activate the virtual environment where you installed redis-iris.")
    print(f"$ iris {shlex.join(arguments)}", flush=True)
    result = subprocess.run(
        [executable, *arguments],
        cwd=KIT,
        env=env,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )
    if result.returncode != 0:
        sys.exit("The command above failed. Fix what it reports, and run this step again.")
    return result.stdout or ""


def load_data() -> None:
    require("REDIS_URL")
    try:
        import redis
    except ImportError:
        sys.exit("The redis package is missing. Run: python -m pip install redis")
    records = json.loads((KIT / SHOP_DATA).read_text(encoding="utf-8"))
    client = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    pipeline = client.pipeline(transaction=False)
    for key, value in records.items():
        pipeline.json().set(key, "$", value)
    pipeline.execute()
    counts: dict[str, int] = {}
    for key in records:
        entity = key.split(":")[1]
        counts[entity] = counts.get(entity, 0) + 1
    summary = ", ".join(f"{count} {entity}" for entity, count in counts.items())
    print(f"data: wrote {len(records)} records ({summary})", flush=True)


CLOUD_KEYS = ("REDIS_CLOUD_API_KEY", "REDIS_CLOUD_API_SECRET")
# The values of each service that the services step writes to .env.
SERVICE_VALUES = {
    "Agent Memory": ("IRIS_AGENT_MEMORY_URL", "IRIS_AGENT_MEMORY_STORE_ID", "IRIS_AGENT_MEMORY_API_KEY"),
    "Agent Playbooks": (
        "IRIS_AGENT_PLAYBOOKS_URL",
        "IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID",
        "IRIS_AGENT_PLAYBOOKS_API_KEY",
        "IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY",
    ),
    "Context Gateway": ("IRIS_CONTEXT_GATEWAY_URL", "IRIS_CONTEXT_GATEWAY_ID", "IRIS_CONTEXT_GATEWAY_API_KEY"),
    "Intent Router": ("IRIS_INTENT_ROUTER_URL", "IRIS_INTENT_ROUTER_ID", "IRIS_INTENT_ROUTER_API_KEY"),
}


def cloud_env() -> dict[str, str]:
    """The environment of the commands that create services: this shell's, plus .env.cloud."""
    cloud = read_env(CLOUD_ENV_FILE)
    missing = [name for name in CLOUD_KEYS if not is_filled(cloud.get(name))]
    if missing:
        sys.exit(f"Missing in .env.cloud: {', '.join(missing)}. Copy .env.cloud.example to .env.cloud and add your two Redis Cloud keys.")
    cloud.setdefault("IRIS_CONFIG", "./iris.toml")
    cloud.setdefault("IRIS_PROFILE", "cloud")
    return {**os.environ, **cloud}


# What the Router's first create command passes as its endpoint, before Redis Cloud has assigned one.
ENDPOINT_NOT_ASSIGNED_YET = "https://endpoint-not-assigned-yet.invalid"


def router_endpoint(name: str, env: dict[str, str]) -> str | None:
    """The endpoint Redis Cloud assigned to the Router with this name, or None when the account has no such Router."""
    listed = json.loads(iris("--json", "intent-router", "service", "list", env=env, capture=True) or "[]")
    routers = listed.get("items", []) if isinstance(listed, dict) else listed
    for router in routers:
        if router.get("name") == name:
            urls = [endpoint["url"] for endpoint in router.get("endpoints", []) if endpoint.get("url")]
            return urls[0] if urls else None
    return None


def service_inputs() -> tuple[str, dict[str, str], dict[str, str]]:
    """What every create command needs: the database's ID, the service names, and the environment with the Redis Cloud keys."""
    require("SHOP_DATABASE_ID")
    return os.environ["SHOP_DATABASE_ID"], service_names(), cloud_env()


def create_memory() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_AGENT_MEMORY_STORE_ID"):
        print(f"services: {names['memory']} is already in .env", flush=True)
    else:
        iris(
            "agent-memory", "service", "create",
            "--name", names["memory"],
            "--database-id", database,
            # A low count, so a short sample conversation shows a summary. The default is 20 and 10.
            "--summarize", "--summarize-after", "6", "--keep-recent", "2",
            "--write-env", ".env",
            env=env,
        )
        load_env()


def create_playbook() -> None:
    database, names, env = service_inputs()
    # An FAQ matches on its question and a Skill on its name and description, so each has its own floor.
    minimum_scores = ("--faq-min-score", "0.7", "--skill-min-score", "0.68")
    if is_set("IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"):
        print(f"services: {names['playbook']} is already in .env", flush=True)
        iris(
            "agent-playbooks", "service", "update", os.environ["IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"],
            *minimum_scores,
            env=env,
        )
    else:
        iris(
            "agent-playbooks", "service", "create",
            "--name", names["playbook"],
            "--database-id", database,
            *minimum_scores,
            "--write-env", ".env",
            env=env,
        )
        load_env()
    if not is_set("IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"):
        # The agent's key can read and propose. Publishing FAQs and Skills needs a second key.
        iris(
            "agent-playbooks", "service", "key", os.environ["IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"],
            "--role", "content",
            "--write", ".env",
            env=env,
        )
        load_env()


def create_gateway() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_CONTEXT_GATEWAY_ID"):
        print(f"services: {names['gateway']} is already in .env", flush=True)
    else:
        iris(
            "context-gateway", "service", "create",
            "--name", names["gateway"],
            "--description", "Tools over the sample shop's records",
            "--tool-exposure-mode", "search",
            "--write-env", ".env",
            env=env,
        )
        load_env()
    gateway = os.environ["IRIS_CONTEXT_GATEWAY_ID"]
    listed = iris("--json", "context-gateway", "--gateway-id", gateway, "upstream", "list", env=env, capture=True)
    upstreams = json.loads(listed or "[]")
    if any(item.get("namespace") == SURFACE_NAMESPACE for item in upstreams):
        print(f"services: the Context Surface {SURFACE_NAMESPACE} is already on {names['gateway']}", flush=True)
    else:
        iris(
            "context-gateway", "--gateway-id", gateway, "upstream", "add",
            "--kind", "context-surface",
            "--name", "Shop records",
            "--namespace", SURFACE_NAMESPACE,
            "--surface-database-id", database,
            "--data-model", DATA_MODEL,
            env=env,
        )


def create_router() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_INTENT_ROUTER_ID"):
        print(f"services: {names['router']} is already in .env", flush=True)
        return
    settings = (
        "--name", names["router"],
        "--database-id", database,
        "--provider", "openai",
        "--model", "text-embedding-3-small",
        "--dimensions", "1536",
        "--template", "custom",
        "--min-score", "0.7",
    )
    # The CLI asks for the Router's endpoint, but Redis Cloud assigns the endpoint
    # only when it creates the Router. So when the account has no Router with this
    # name yet, the Router is created first, and its endpoint is read back.
    url = router_endpoint(names["router"], env)
    if not url:
        iris("intent-router", "service", "create", *settings, "--url", ENDPOINT_NOT_ASSIGNED_YET, env=env)
        url = router_endpoint(names["router"], env)
    if not url:
        sys.exit("Redis Cloud has not given the Router an endpoint yet. Run this step again in a minute.")
    iris(
        "intent-router", "service", "create", *settings,
        "--url", url,
        # A new Router can take a few minutes to be ready. --reuse picks up the Router
        # created above, or one from an earlier run that stopped while it was waiting.
        "--wait", "--wait-timeout", "600",
        "--reuse",
        "--write-env", ".env",
        env=env,
    )
    load_env()


def create_services() -> None:
    create_memory()
    create_playbook()
    create_gateway()
    create_router()
    print("services: the four services are ready, and their values are in .env", flush=True)


def load_intents() -> None:
    require("IRIS_INTENT_ROUTER_URL", "IRIS_INTENT_ROUTER_ID", "IRIS_INTENT_ROUTER_API_KEY")
    iris("intent-router", "intents", "add", "--file", INTENTS)
    print(f"intents: defined the intents in {INTENTS}", flush=True)


def load_faqs() -> None:
    require("IRIS_AGENT_PLAYBOOKS_URL", "IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY")
    iris("agent-playbooks", "faqs", "sync", FAQS, "--publish", "all")
    print(f"faqs: created and published the FAQs in {FAQS}/", flush=True)


def load_skills() -> None:
    require("IRIS_AGENT_PLAYBOOKS_URL", "IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY")
    iris("agent-playbooks", "skills", "sync", SKILLS, "--publish", "all")
    print(f"skills: created and published the Skills in {SKILLS}/", flush=True)


def check() -> None:
    """Reports what is set and what is missing. Prints names only, never a value."""
    cloud = read_env(CLOUD_ENV_FILE)
    yours = [(".env.cloud", name, is_filled(cloud.get(name))) for name in CLOUD_KEYS]
    yours += [(".env", name, is_set(name)) for name in ("REDIS_URL", "SHOP_DATABASE_ID")]
    print(f"check: the iris CLI is {'on your PATH' if shutil.which('iris') else 'missing: install redis-iris'}")
    print("check: values you provide")
    for where, name, filled in yours:
        print(f"  {where:<11} {name:<24} {'set' if filled else 'missing'}")
    print(f"check: services, named {', '.join(service_names().values())}")
    created = True
    for service, names in SERVICE_VALUES.items():
        missing = [name for name in names if not is_set(name)]
        created = created and not missing
        print(f"  {service:<16} {'in .env' if not missing else 'not created yet (missing ' + ', '.join(missing) + ')'}")
    if not all(filled for _, _, filled in yours):
        sys.exit("check: fill in the missing values, and run this command again.")
    if not created:
        print("check: ready for `python scripts/seed/setup.py`.")
    else:
        print("check: the services are in .env. Try `python scripts/ask.py \"where is my order\"`.")


def list_databases() -> None:
    iris("agent-memory", "databases", "list", env=cloud_env())


def set_value(name: str, value: str) -> None:
    """Writes one setting to .env, in place of its line there or at the end."""
    if name not in SETTINGS:
        sys.exit(f"`set` writes only {' and '.join(SETTINGS)}. Add other values to .env in your editor.")
    if not re.fullmatch(r"[A-Za-z0-9-]+", value):
        sys.exit(f"{name} can hold letters, digits, and hyphens only.")
    if not ENV_FILE.exists():
        sys.exit("There is no .env yet. Copy .env.example to .env first.")
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    setting = re.compile(rf"\s*#?\s*{name}\s*=")
    kept = [line for line in lines if not setting.match(line)]
    first = next((index for index, line in enumerate(lines) if setting.match(line)), len(kept))
    kept.insert(first, f"{name}='{value}'")
    ENV_FILE.write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(f"set: {name} is {value} in .env", flush=True)


def main() -> None:
    if sys.argv[1:2] == ["set"]:
        if len(sys.argv) != 4:
            sys.exit("Usage: python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>")
        set_value(sys.argv[2], sys.argv[3])
        return
    chosen = sys.argv[1:] or list(STEPS)
    known = STEPS + SERVICE_STEPS + HELPERS
    unknown = [step for step in chosen if step not in known]
    if unknown:
        sys.exit(f"Unknown step: {', '.join(unknown)}. Choose from: {', '.join(known)}")
    if "services" in chosen:
        # `services` already creates all four, so a service named beside it is not created twice.
        chosen = [step for step in chosen if step not in SERVICE_STEPS]
    actions = {
        "check": check,
        "databases": list_databases,
        "data": load_data,
        "services": create_services,
        "memory": create_memory,
        "playbook": create_playbook,
        "gateway": create_gateway,
        "router": create_router,
        "intents": load_intents,
        "faqs": load_faqs,
        "skills": load_skills,
    }
    for step in HELPERS + ("data", "services") + SERVICE_STEPS + ("intents", "faqs", "skills"):
        if step in chosen:
            load_env()
            actions[step]()


if __name__ == "__main__":
    main()
