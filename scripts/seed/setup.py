"""Sets up the getting-started sample shop: its records and its Redis Iris services.

    python scripts/seed/setup.py             # every step below, in order
    python scripts/seed/setup.py data        # only the shop records
    python scripts/seed/setup.py services    # only the four Iris services
    python scripts/seed/setup.py router      # only one service: memory, playbook, gateway, or router
    python scripts/seed/setup.py intents     # only the Intent Router intents
    python scripts/seed/setup.py faqs        # only the Agent Playbooks FAQs
    python scripts/seed/setup.py skills      # only the Agent Playbooks Skills

    python scripts/seed/setup.py memory --reuse   # finishes a service that exists and has no key in .env

    python scripts/seed/setup.py plan        # what every step would do, with its iris commands
    python scripts/seed/setup.py plan router # the same for the steps you name
    python scripts/seed/setup.py check       # which values are set and which are missing
    python scripts/seed/setup.py databases   # the databases of your Redis Cloud account
    python scripts/seed/setup.py set SHOP_DATABASE_ID 12345678   # writes one setting to .env
    python scripts/seed/setup.py unset memory   # removes a deleted service's values from .env

    python scripts/seed/setup.py delete          # deletes what this setup created, after you confirm
    python scripts/seed/setup.py delete router   # only the parts you name: router, gateway, playbook, memory, or data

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

A step can stop after Redis Cloud created the service and before the CLI wrote
its key to .env, for example when the network fails. Running the step again
then reports that the name already exists. Add --reuse to finish it:
`python scripts/seed/setup.py memory --reuse` creates a key for the existing
service and writes its values to .env. Use --reuse only for a service that
this setup created, because it takes any service that has the name.

The other commands create nothing. `plan` prints what each step would do and
the iris commands it would run, with your service names and your database's
ID in them. It contacts nothing and reads no key, so you can read the commands
before anything is created. `check` reports each value as set or
missing and never prints a value, so its output is safe to share. `databases`
lists the databases of your account with their IDs, which is where the value
of SHOP_DATABASE_ID comes from. `set` writes SHOP_DATABASE_ID or
SHOP_NAME_PREFIX to .env without showing the rest of the file, so a coding
agent can record your choices without opening the file that holds your keys.
`unset` removes the values of the services you name from .env: memory,
playbook, gateway, or router. Run it after you deleted a service, so the
services step creates that service again. It removes the service's key from
.env, and Redis Cloud can't show a key again.

`delete` removes what this setup created, and nothing else. For each service
whose ID is in .env, it revokes the service's keys, deletes the service, and
removes its values from .env. For Agent Memory it first forgets the sample
customer. `delete data` removes the records of data/shop-data.json from your
database, key by key. It lists what it will delete and asks you to type yes.
Add --yes to skip the question. It leaves your database, your Redis Cloud keys,
and Lens to you, because you created them in the console.

The Redis Cloud keys in .env.cloud are passed only to the iris commands of the
services step and of `delete`. They are never written to .env, so the scripts that play the
agent (scripts/ask.py, scripts/try_memory.py) never receive them.
"""

import json
import os
import re
import shlex
import shutil
import ssl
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


def python_has_certificates() -> bool:
    """False when this Python has no certificate bundle to verify HTTPS with, as a python.org build on macOS has none until its certificates are installed."""
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        return True
    paths = ssl.get_default_verify_paths()
    return bool(paths.cafile or paths.capath)


# True once load_env has pointed this Python at certifi's certificate bundle. `check` reports it.
USES_CERTIFI = False


def load_env() -> None:
    """Reads .env into the environment. Values in .env win, so a step sees what an earlier step wrote."""
    global USES_CERTIFI
    os.environ.update(read_env(ENV_FILE))
    if not python_has_certificates():
        # Without a bundle, every HTTPS call fails with CERTIFICATE_VERIFY_FAILED. certifi is installed with redis-iris.
        try:
            import certifi
        except ImportError:
            return
        os.environ["SSL_CERT_FILE"] = certifi.where()
        USES_CERTIFI = True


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


def as_typed(arguments: tuple[str, ...]) -> str:
    """One iris command as a person would type it: quoted only where the shell needs it."""

    def quote(argument: str) -> str:
        if re.fullmatch(r"<[a-z][a-z-]*>", argument):
            return argument  # a placeholder that `plan` prints, such as <database-id>
        if "'" in argument and not re.search(r'["$`\\!]', argument):
            return f'"{argument}"'
        return shlex.quote(argument)

    return "$ iris " + " ".join(quote(argument) for argument in arguments)


def iris(*arguments: str, env: dict[str, str] | None = None, capture: bool = False) -> str:
    """Prints and runs one iris CLI command, and stops the script if it fails."""
    executable = shutil.which("iris")
    if not executable:
        sys.exit("The iris CLI is not on your PATH. Activate the virtual environment where you installed redis-iris.")
    print(as_typed(arguments), flush=True)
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


# Set by --reuse on the command line. The create commands of memory, playbook, and gateway then take
# the service that already has the name, in place of failing, and create a key for it.
REUSE = False


def reuse_option() -> tuple[str, ...]:
    return ("--reuse",) if REUSE else ()


# The iris commands of the steps. Each function returns the arguments of one command, so the
# step that runs the command and `plan`, which only prints it, can't drift apart.


def memory_command(name: str, database: str) -> tuple[str, ...]:
    return (
        "agent-memory", "service", "create",
        "--name", name,
        "--database-id", database,
        # A low count, so a short sample conversation shows a summary. The default is 20 and 10.
        "--summarize", "--summarize-after", "6", "--keep-recent", "2",
        # Passed explicitly, because the CLI and the console start from different intervals.
        "--extraction-cadence", "60s",
        "--write-env", ".env",
    )


# An FAQ matches on its question and a Skill on its name and description, so each has its own floor.
PLAYBOOK_MINIMUM_SCORES = ("--faq-min-score", "0.7", "--skill-min-score", "0.68")


def playbook_command(name: str, database: str) -> tuple[str, ...]:
    return (
        "agent-playbooks", "service", "create",
        "--name", name,
        "--database-id", database,
        *PLAYBOOK_MINIMUM_SCORES,
        "--write-env", ".env",
    )


def playbook_update_command(playbook: str) -> tuple[str, ...]:
    return ("agent-playbooks", "service", "update", playbook, *PLAYBOOK_MINIMUM_SCORES)


def playbook_content_key_command(playbook: str) -> tuple[str, ...]:
    # The agent's key can read and propose. Publishing FAQs and Skills needs a second key.
    return ("agent-playbooks", "service", "key", playbook, "--role", "content", "--write", ".env")


def gateway_command(name: str) -> tuple[str, ...]:
    return (
        "context-gateway", "service", "create",
        "--name", name,
        "--description", "Tools over the sample shop's records",
        "--tool-exposure-mode", "search",
        "--write-env", ".env",
    )


def surface_command(gateway: str, database: str) -> tuple[str, ...]:
    return (
        "context-gateway", "--gateway-id", gateway, "upstream", "add",
        "--kind", "context-surface",
        "--name", "Shop records",
        "--namespace", SURFACE_NAMESPACE,
        "--surface-database-id", database,
        "--data-model", DATA_MODEL,
    )


def router_command(name: str, database: str, url: str, wait: bool) -> tuple[str, ...]:
    settings = (
        "intent-router", "service", "create",
        "--name", name,
        "--database-id", database,
        "--provider", "openai",
        "--model", "text-embedding-3-small",
        "--dimensions", "1536",
        "--template", "custom",
        "--min-score", "0.7",
        "--url", url,
    )
    if not wait:
        return settings
    # A new Router can take a few minutes to be ready. --reuse picks up the Router
    # that the first command created, or one from an earlier run that stopped while it was waiting.
    return (*settings, "--wait", "--wait-timeout", "600", "--reuse", "--write-env", ".env")


INTENTS_COMMAND = ("intent-router", "intents", "add", "--file", INTENTS)
FAQS_COMMAND = ("agent-playbooks", "faqs", "sync", FAQS, "--publish", "all")
SKILLS_COMMAND = ("agent-playbooks", "skills", "sync", SKILLS, "--publish", "all")


def create_memory() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_AGENT_MEMORY_STORE_ID"):
        print(f"services: {names['memory']} is already in .env", flush=True)
    else:
        iris(*memory_command(names["memory"], database), *reuse_option(), env=env)
        load_env()


def create_playbook() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"):
        print(f"services: {names['playbook']} is already in .env", flush=True)
        iris(*playbook_update_command(os.environ["IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"]), env=env)
    else:
        iris(*playbook_command(names["playbook"], database), *reuse_option(), env=env)
        load_env()
    if not is_set("IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"):
        iris(*playbook_content_key_command(os.environ["IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"]), env=env)
        load_env()


def create_gateway() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_CONTEXT_GATEWAY_ID"):
        print(f"services: {names['gateway']} is already in .env", flush=True)
    else:
        iris(*gateway_command(names["gateway"]), *reuse_option(), env=env)
        load_env()
    gateway = os.environ["IRIS_CONTEXT_GATEWAY_ID"]
    listed = iris("--json", "context-gateway", "--gateway-id", gateway, "upstream", "list", env=env, capture=True)
    upstreams = json.loads(listed or "[]")
    if any(item.get("namespace") == SURFACE_NAMESPACE for item in upstreams):
        print(f"services: the Context Surface {SURFACE_NAMESPACE} is already on {names['gateway']}", flush=True)
    else:
        iris(*surface_command(gateway, database), env=env)


def create_router() -> None:
    database, names, env = service_inputs()
    if is_set("IRIS_INTENT_ROUTER_ID"):
        print(f"services: {names['router']} is already in .env", flush=True)
        return
    # The CLI asks for the Router's endpoint, but Redis Cloud assigns the endpoint
    # only when it creates the Router. So when the account has no Router with this
    # name yet, the Router is created first, and its endpoint is read back.
    url = router_endpoint(names["router"], env)
    if not url:
        iris(*router_command(names["router"], database, ENDPOINT_NOT_ASSIGNED_YET, wait=False), env=env)
        url = router_endpoint(names["router"], env)
    if not url:
        sys.exit("Redis Cloud has not given the Router an endpoint yet. Run this step again in a minute.")
    iris(*router_command(names["router"], database, url, wait=True), env=env)
    load_env()


def create_services() -> None:
    create_memory()
    create_playbook()
    create_gateway()
    create_router()
    print("services: the four services are ready, and their values are in .env", flush=True)


def load_intents() -> None:
    require("IRIS_INTENT_ROUTER_URL", "IRIS_INTENT_ROUTER_ID", "IRIS_INTENT_ROUTER_API_KEY")
    iris(*INTENTS_COMMAND)
    print(f"intents: defined the intents in {INTENTS}", flush=True)


def load_faqs() -> None:
    require("IRIS_AGENT_PLAYBOOKS_URL", "IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY")
    iris(*FAQS_COMMAND)
    print(f"faqs: created and published the FAQs in {FAQS}/", flush=True)


def load_skills() -> None:
    require("IRIS_AGENT_PLAYBOOKS_URL", "IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY")
    iris(*SKILLS_COMMAND)
    print(f"skills: created and published the Skills in {SKILLS}/", flush=True)


def plan(chosen: list[str]) -> None:
    """Prints what each chosen step would do, with its iris commands. Runs nothing and reads no key."""
    names = service_names()
    database = os.environ["SHOP_DATABASE_ID"] if is_set("SHOP_DATABASE_ID") else "<database-id>"

    def value(name: str, placeholder: str) -> str:
        return os.environ[name] if is_set(name) else placeholder

    def show(step: str, what: str, *commands: tuple[str, ...]) -> None:
        print(f"\n{step}: {what}")
        for command in commands:
            print(as_typed(command))

    def plan_data() -> None:
        records = json.loads((KIT / SHOP_DATA).read_text(encoding="utf-8"))
        show("data", f"writes the {len(records)} records in {SHOP_DATA} to the database in REDIS_URL as JSON documents. It runs no iris command.")

    def plan_memory() -> None:
        if is_set("IRIS_AGENT_MEMORY_STORE_ID"):
            show("memory", f"{names['memory']} is already in .env, so this step creates nothing.")
        else:
            show("memory", f"creates the Agent Memory service {names['memory']} and its key.", memory_command(names["memory"], database))

    def plan_playbook() -> None:
        playbook = value("IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "<playbook-id>")
        if is_set("IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"):
            what = f"{names['playbook']} is already in .env, so this step only sets its two minimum scores again."
            commands = [playbook_update_command(playbook)]
        else:
            what = f"creates the playbook {names['playbook']} and its agent key."
            commands = [playbook_command(names["playbook"], database)]
        if not is_set("IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"):
            what += " It also creates a second key, which can publish FAQs and Skills."
            commands.append(playbook_content_key_command(playbook))
        show("playbook", what, *commands)

    def plan_gateway() -> None:
        gateway = value("IRIS_CONTEXT_GATEWAY_ID", "<gateway-id>")
        surface = surface_command(gateway, database)
        if is_set("IRIS_CONTEXT_GATEWAY_ID"):
            show("gateway", f"{names['gateway']} is already in .env. This step adds the Context Surface over the shop's records when the Gateway has none.", surface)
        else:
            show("gateway", f"creates the Gateway {names['gateway']} and its key, then a Context Surface that generates tools from the shop's records.", gateway_command(names["gateway"]), surface)

    def plan_router() -> None:
        if is_set("IRIS_INTENT_ROUTER_ID"):
            show("router", f"{names['router']} is already in .env, so this step creates nothing.")
        else:
            show(
                "router",
                f"creates the Router {names['router']} and its key. Redis Cloud assigns the Router's endpoint when it creates the Router, "
                "so the first command creates it and the second passes the assigned endpoint and waits until the Router is ready, which takes about three minutes.",
                router_command(names["router"], database, ENDPOINT_NOT_ASSIGNED_YET, wait=False),
                router_command(names["router"], database, "<router-endpoint>", wait=True),
            )

    steps = {
        "data": plan_data,
        "memory": plan_memory,
        "playbook": plan_playbook,
        "gateway": plan_gateway,
        "router": plan_router,
        "intents": lambda: show("intents", f"defines the intents in {INTENTS} on the Router, each with its examples and its target.", INTENTS_COMMAND),
        "faqs": lambda: show("faqs", f"creates the FAQs in {FAQS}/ on the playbook and publishes them.", FAQS_COMMAND),
        "skills": lambda: show("skills", f"creates the Skills in {SKILLS}/ on the playbook and publishes them.", SKILLS_COMMAND),
    }
    if "services" in chosen:
        chosen = [*chosen, *SERVICE_STEPS]
    print("plan: nothing has run. Each line that starts with $ is an iris command that the step runs to create or load something.")
    print("plan: the gateway and router steps also run iris list commands, to read an ID or an endpoint back.")
    for step, show_step in steps.items():
        if step in chosen:
            show_step()
    print(f"\nplan: run these steps with `python scripts/seed/setup.py{''.join(' ' + step for step in sys.argv[2:])}`.")


def check() -> None:
    """Reports what is set and what is missing. Prints names only, never a value."""
    cloud = read_env(CLOUD_ENV_FILE)
    yours = [(".env.cloud", name, is_filled(cloud.get(name))) for name in CLOUD_KEYS]
    yours += [(".env", name, is_set(name)) for name in ("REDIS_URL", "SHOP_DATABASE_ID")]
    print(f"check: the iris CLI is {'on your PATH' if shutil.which('iris') else 'missing: install redis-iris'}")
    if USES_CERTIFI:
        print("check: this Python has no certificate bundle, so the kit's scripts use certifi's.")
        print("       Before an iris command that you run yourself, run: export SSL_CERT_FILE=$(python -m certifi)")
    print("check: values you set")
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


# The step that creates each service, and the service's name in SERVICE_VALUES.
SERVICE_OF_STEP = {"memory": "Agent Memory", "playbook": "Agent Playbooks", "gateway": "Context Gateway", "router": "Intent Router"}


def unset_services(steps: list[str]) -> None:
    """Removes the values of the named services from .env. Prints names only, never a value."""
    unknown = [step for step in steps if step not in SERVICE_OF_STEP]
    if unknown or not steps:
        sys.exit(f"Usage: python scripts/seed/setup.py unset <service> ... Choose from: {', '.join(SERVICE_OF_STEP)}")
    if not ENV_FILE.exists():
        sys.exit("There is no .env.")
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    for step in steps:
        service = SERVICE_OF_STEP[step]
        names = SERVICE_VALUES[service]
        kept = [line for line in lines if line.split("=", 1)[0].strip() not in names]
        print(f"unset: removed {len(lines) - len(kept)} values of {service} from .env", flush=True)
        lines = kept
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


# What `delete` removes, in this order: the four services and the shop's records.
DELETABLE = ("router", "gateway", "playbook", "memory", "data")
# The variable in .env that holds each service's ID, and the iris command group that deletes the service.
SERVICE_ID = {
    "router": ("IRIS_INTENT_ROUTER_ID", "intent-router"),
    "gateway": ("IRIS_CONTEXT_GATEWAY_ID", "context-gateway"),
    "playbook": ("IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID", "agent-playbooks"),
    "memory": ("IRIS_AGENT_MEMORY_STORE_ID", "agent-memory"),
}
# The customer of the sample conversation that scripts/try_memory.py saves.
SAMPLE_CUSTOMER = "cust-001"


def delete_records() -> None:
    """Deletes the records that the data step wrote: exactly the keys in data/shop-data.json."""
    try:
        import redis
    except ImportError:
        sys.exit("The redis package is missing. Run: python -m pip install redis")
    keys = list(json.loads((KIT / SHOP_DATA).read_text(encoding="utf-8")))
    client = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    deleted = client.unlink(*keys)
    print(f"delete: removed {deleted} of the {len(keys)} records in {SHOP_DATA} from your database", flush=True)


def forget_sample_customer() -> None:
    """Deletes the sample conversation and its memories, so they are gone before the store is."""
    try:
        from redis_iris.agent_memory import AgentMemory

        forgotten = AgentMemory.from_env().forget(SAMPLE_CUSTOMER)
        print(f"delete: forgot {SAMPLE_CUSTOMER} ({forgotten.sessions} sessions, {forgotten.memories} memories)", flush=True)
    except Exception as error:  # the store is deleted next, with everything it holds
        print(f"delete: could not forget {SAMPLE_CUSTOMER} ({type(error).__name__}). Deleting the store removes its sessions and memories.", flush=True)


def delete_service(step: str, env: dict[str, str]) -> None:
    """Revokes one service's keys, deletes the service, and removes its values from .env."""
    variable, group = SERVICE_ID[step]
    service = os.environ[variable]
    listed = json.loads(iris("--json", "identity", "keys", "list", "--resource-id", service, env=env, capture=True) or "{}")
    # A key that also grants access to another service is not this setup's key, so it stays.
    keys = [key["keyId"] for key in listed.get("items", []) if all(grant.get("resourceId") == service for grant in key.get("grants", []))]
    if step == "memory":
        forget_sample_customer()
    if keys:
        iris("identity", "keys", "revoke", *keys, "--yes", env=env)
    if step == "gateway":
        upstreams = json.loads(iris("--json", "context-gateway", "--gateway-id", service, "upstream", "list", env=env, capture=True) or "[]")
        if any(item.get("namespace") == SURFACE_NAMESPACE for item in upstreams):
            iris("context-gateway", "--gateway-id", service, "upstream", "delete", SURFACE_NAMESPACE, "--yes", env=env)
    iris(group, "service", "delete", service, "--yes", env=env)
    unset_services([step])


def delete_setup(parts: list[str], confirmed: bool) -> None:
    """Deletes what this setup created: the services with their keys, and the shop's records."""
    unknown = [part for part in parts if part not in DELETABLE]
    if unknown:
        sys.exit(f"Usage: python scripts/seed/setup.py delete [part ...] [--yes]. Choose from: {', '.join(DELETABLE)}")
    load_env()
    found = []
    print("delete: this deletes what the setup created:", flush=True)
    for part in [part for part in DELETABLE if part in (parts or DELETABLE)]:
        if part == "data":
            if is_set("REDIS_URL"):
                print(f"  the records of {SHOP_DATA} in your database", flush=True)
                found.append(part)
            else:
                print("  the records: REDIS_URL is not in .env, so they are left as they are", flush=True)
        elif is_set(SERVICE_ID[part][0]):
            print(f"  {SERVICE_OF_STEP[part]} {os.environ[SERVICE_ID[part][0]]}, with its keys and its values in .env", flush=True)
            found.append(part)
        else:
            print(f"  {SERVICE_OF_STEP[part]}: no ID in .env, so there is nothing to delete", flush=True)
    if not found:
        print("delete: there is nothing to delete.", flush=True)
        return
    if not confirmed:
        if not sys.stdin.isatty():
            sys.exit("delete: nothing was deleted. Add --yes to delete without the question.")
        try:
            answer = input("delete: a delete can't be undone. Type yes to continue: ")
        except EOFError:
            answer = ""
        if answer.strip().lower() != "yes":
            sys.exit("delete: nothing was deleted.")
    env = cloud_env() if any(part != "data" for part in found) else None
    for part in found:
        if part == "data":
            delete_records()
        else:
            delete_service(part, env)
    print("delete: done. Your database, your Redis Cloud keys, and Lens are left as they are.", flush=True)
    if "router" in found:
        print("delete: the Router finishes deleting after about two minutes. Wait for that before you delete the database.", flush=True)


def main() -> None:
    global REUSE
    if "--reuse" in sys.argv:
        REUSE = True
        sys.argv.remove("--reuse")
    if sys.argv[1:2] == ["set"]:
        if len(sys.argv) != 4:
            sys.exit("Usage: python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>")
        set_value(sys.argv[2], sys.argv[3])
        return
    if sys.argv[1:2] == ["unset"]:
        unset_services(sys.argv[2:])
        return
    if sys.argv[1:2] == ["delete"]:
        delete_setup([part for part in sys.argv[2:] if part != "--yes"], "--yes" in sys.argv)
        return
    planning = sys.argv[1:2] == ["plan"]
    chosen = sys.argv[2 if planning else 1:] or list(STEPS)
    known = STEPS + SERVICE_STEPS + (() if planning else HELPERS)
    unknown = [step for step in chosen if step not in known]
    if unknown:
        sys.exit(f"Unknown step: {', '.join(unknown)}. Choose from: {', '.join(known)}")
    if planning:
        load_env()
        plan(chosen)
        return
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
