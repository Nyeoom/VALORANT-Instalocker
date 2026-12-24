"""VALORANT Instalocker backend: waits for agent select and locks the chosen agent."""
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
import webbrowser
from sys import argv

import eel
import psutil
from screeninfo import get_monitors
from valclient.client import Client
from valclient.exceptions import PhaseError, ResponseError

"""
CONSTANTS
"""

# PyInstaller one-file builds unpack the app into sys._MEIPASS. Eel resolves its web
# directory against that folder, so keep the relative name in frozen builds.
FROZEN = getattr(sys, "frozen", False)
APP_ROOT = sys._MEIPASS if FROZEN else os.path.dirname(os.path.abspath(__file__))
WEB_DIR = "web" if FROZEN else os.path.join(APP_ROOT, "web")
AGENTS_FILE = os.path.join(APP_ROOT, "web", "json", "agents.json")
SETTINGS_FILE = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "VALORANT Instalocker",
    "settings.json",
)

# Socials, don't touch! >:(
INSTAGRAM = "https://www.instagram.com/kronsuki/"
GITHUB = "https://github.com/SuppliedOrange/"

# Customize this to your preference
LOOP_DELAY = 3  # Do not set this to less than 3 unless you know what you're doing.
LOCK_DELAY = 0
HOVER_DELAY = 0

# Used by the iterating runtime code. AGENT is the UUID of the current target and
# _SESSION_ID increments on every start/stop so stale attempts exit on their next check.
AGENT = None
AGENT_NAME = None
RUNNING = False
CONTINUOUS = False  # False = lock once and stop; True = keep locking every game
SEEN_MATCHES = []
MAX_SEEN_MATCHES = 20
_SESSION_ID = 0

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)
REGION_PATTERNS = (
    re.compile(rb"regions/([a-z]+)"),
    re.compile(rb"config/([a-z]+)"),
)

VALORANT_PROCESS_NAMES = [
    "VALORANT.exe",
    "VALORANT-Win64-Shipping.exe",
    "VALORANT-Win32-Shipping.exe",
]

# Enable or disable debugging through an arg.
DEBUG = any("--debug" in arg.lower() for arg in argv)
logger = logging.getLogger("VALORANT_INSTALOCKER")

if DEBUG:
    log_path = os.path.join(os.getcwd(), "valorant_instalocker.log")
    try:
        with open(log_path, "w", encoding="utf-8"):
            pass  # erase previous run before the log handler opens the file
    except OSError:
        log_path = os.path.join(tempfile.gettempdir(), "valorant_instalocker.log")
    logging.basicConfig(
        filename=log_path,
        encoding="utf-8",
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    logger.debug(
        "Preferences: loop delay: %s, lock delay: %s, hover delay: %s",
        LOOP_DELAY,
        LOCK_DELAY,
        HOVER_DELAY,
    )


def get_window_size():
    """Return the primary monitor's dimensions scaled down for the app window."""
    try:
        monitors = list(get_monitors())
    except Exception:
        monitors = []
    primary = next((m for m in monitors if getattr(m, "is_primary", False)), None)
    if primary is None and monitors:
        primary = monitors[0]
    if primary is None:
        return (1280, 720)
    return (int(primary.width / 1.7), int(primary.height / 1.7))


def load_agent_codes(path=AGENTS_FILE):
    """Load the agent name -> UUID table from the web app's JSON; fail loudly if broken."""
    with open(path, "r", encoding="utf-8") as agents_file:
        codes = json.load(agents_file)

    if not isinstance(codes, dict) or not codes:
        raise ValueError(f"{path} must contain a non-empty JSON object")
    for name, code in codes.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Invalid agent name in {path}: {name!r}")
        if not isinstance(code, str) or not UUID_PATTERN.match(code):
            raise ValueError(f"Invalid UUID for {name} in {path}: {code!r}")
    return codes


def _parse_bool(value):
    """Parse a boolean setting from JS/JSON inputs safely."""
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on", "continuous")
    return bool(value)


def load_settings(path=None):
    """Load persisted settings, falling back to defaults when missing or invalid."""
    target = SETTINGS_FILE if path is None else path
    settings = {"continuous": False}
    try:
        with open(target, "r", encoding="utf-8") as settings_file:
            data = json.load(settings_file)
    except (OSError, ValueError) as error:
        logger.debug("Could not load settings from %s: %s", target, error)
        return settings
    if isinstance(data, dict):
        settings["continuous"] = _parse_bool(data.get("continuous", False))
    return settings


def save_settings(settings, path=None):
    """Persist settings to disk; failures are logged and never break locking."""
    target = SETTINGS_FILE if path is None else path
    try:
        parent = os.path.dirname(target)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(target, "w", encoding="utf-8") as settings_file:
            json.dump(settings, settings_file, indent=2)
    except OSError as error:
        logger.debug("Could not save settings to %s: %s", target, error)


# Single source of truth for the backend; web/json/agents.json also drives the UI list.
AGENT_CODES = load_agent_codes()
VALID_REGIONS = set(Client.fetch_regions())
SCREEN_DIMENSIONS = get_window_size()
CONTINUOUS = load_settings()["continuous"]

"""
FUNCTIONS
"""


def get_region(log_path=None):
    """Return the region code from VALORANT's ShooterGame.log, or None if it isn't there."""
    if log_path is None:
        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            logger.debug("LOCALAPPDATA is not set; cannot locate ShooterGame.log")
            return None
        log_path = os.path.join(
            local_app_data, "VALORANT", "Saved", "Logs", "ShooterGame.log"
        )

    try:
        with open(log_path, "rb") as log_file:
            lines = log_file.readlines()
    except OSError as error:
        logger.debug("Could not read ShooterGame.log at %s: %s", log_path, error)
        return None

    logger.debug("Lines from ShooterGame.log: %d", len(lines))

    for pattern in REGION_PATTERNS:
        for line in lines:
            match = pattern.search(line.lower())
            if match is None:
                continue
            region = match.group(1).decode("ascii")
            if region in VALID_REGIONS:
                logger.debug("Region: %s", region)
                return region

    logger.debug("Region not found in ShooterGame.log")
    return None


def valorant_running():
    """Return True if a VALORANT game process is in the process list."""
    process_names = set()
    try:
        for process in psutil.process_iter(["name"]):
            name = process.info.get("name")
            if name:
                process_names.add(name)
    except psutil.Error as error:
        logger.debug("Could not enumerate processes: %s", error)

    running = any(name in process_names for name in VALORANT_PROCESS_NAMES)
    if not running:
        logger.debug("VALORANT process not found. Process list: %s", sorted(process_names))
    return running


def error_alert(line1, line2, duration, session_id=None):
    """Show an error in the UI, wait, then return to agent selection."""
    if session_id is not None and session_id != _SESSION_ID:
        logger.debug("Ignoring alert for stale session %s: %s %s", session_id, line1, line2)
        return

    logger.error("Error alert raised: %s %s", line1, line2)

    # Clear the active session before alerting so a click during the sleep starts fresh
    # instead of retargeting a loop that is about to exit.
    if RUNNING or AGENT is not None:
        stop_lock()
    alert_session = _SESSION_ID

    eel.alertUser(str(line1), str(line2))
    eel.sleep(duration)
    if _SESSION_ID == alert_session:
        eel.askUserToChooseAgent()


def _raise_for_pregame_error(response, action):
    """valclient's post() returns API error bodies instead of raising; surface them."""
    if isinstance(response, dict):
        status = response.get("httpStatus")
        if isinstance(status, int) and status >= 400:
            message = response.get("message") or response.get("errorCode") or f"HTTP {status}"
            raise ResponseError(f"Could not {action} agent: {message}")


@eel.expose
def stop_lock():
    """Stop the locking loop and forget the current target."""
    global RUNNING, AGENT, AGENT_NAME, _SESSION_ID

    _SESSION_ID += 1
    RUNNING = False
    AGENT = None
    AGENT_NAME = None
    eel.hideStopButton()
    logger.debug("Stopping agent locking")


@eel.expose
def get_settings():
    """Return the persisted settings for the UI."""
    return {"continuous": CONTINUOUS}


@eel.expose
def set_continuous(enabled):
    """Enable or disable continuous mode (keep locking every game until stopped)."""
    global CONTINUOUS

    CONTINUOUS = _parse_bool(enabled)
    save_settings({"continuous": CONTINUOUS})
    logger.debug("Continuous mode set to %s", CONTINUOUS)
    return CONTINUOUS


def _lock_loop(client, session_id):
    """Poll for agent select and lock the current target; exits on once-lock, stop, or error."""
    showing_locked = False

    while RUNNING and session_id == _SESSION_ID:
        eel.sleep(LOOP_DELAY)
        if not RUNNING or session_id != _SESSION_ID:
            break

        logger.debug("Rechecking for pre-game...")
        try:
            match = client.pregame_fetch_match()
        except PhaseError:
            logger.debug("Not in pre-game, skipping iteration.")
            if showing_locked and session_id == _SESSION_ID:
                eel.changeStatus("WAITING FOR PRE-GAME")
                showing_locked = False
            continue
        except Exception as error:
            logger.error("Exception occurred while checking for pre-game: %s", error)
            logger.exception("Stack trace:")
            error_alert("ERROR", str(error), 12, session_id=session_id)
            return

        match_id = match.get("ID") if isinstance(match, dict) else None
        if not match_id:
            logger.error("Pre-game response did not include a match ID: %r", match)
            error_alert("NO MATCH DATA", "CRITICAL ERROR", 5, session_id=session_id)
            return

        logger.debug("Match ID: %s", match_id)
        if match_id in SEEN_MATCHES:
            logger.debug("Match %s was already seen, skipping iteration.", match_id)
            continue

        # Capture the target once so select and lock always name the same agent even if
        # the user picks another agent while the request sequence is in flight.
        target_code = AGENT
        target_name = AGENT_NAME
        if not target_code:
            error_alert("NO AGENT SELECTED", "PICK AN AGENT", 5, session_id=session_id)
            return

        logger.debug("Pregame found. Locking %s (%s)", target_name, target_code)

        eel.changeStatus("LOCKING")
        start_time = time.time()
        try:
            eel.sleep(HOVER_DELAY)
            if not RUNNING or session_id != _SESSION_ID:
                logger.debug("Session stopped before selecting agent.")
                return
            _raise_for_pregame_error(client.pregame_select_character(target_code), "select")
            logger.debug("Selected agent: %s with code %s", target_name, target_code)

            eel.sleep(LOCK_DELAY)
            if not RUNNING or session_id != _SESSION_ID:
                logger.debug("Session stopped before locking agent.")
                return
            _raise_for_pregame_error(client.pregame_lock_character(target_code), "lock")
            logger.debug("Locked agent: %s with code %s", target_name, target_code)
        except PhaseError:
            logger.debug("Pre-game ended before the agent could be locked.")
            if session_id == _SESSION_ID:
                eel.changeStatus("WAITING FOR PRE-GAME")
            continue
        except Exception as error:
            logger.error("Exception occurred during agent locking: %s", error)
            logger.exception("Stack trace:")
            error_alert("ERROR", str(error), 12, session_id=session_id)
            return

        SEEN_MATCHES.append(match_id)
        del SEEN_MATCHES[:-MAX_SEEN_MATCHES]

        logger.debug("Agent selection process took %.2f seconds", time.time() - start_time)
        if session_id != _SESSION_ID:
            logger.debug("Session ended while locking; not updating status.")
            return

        if not CONTINUOUS:
            stop_lock()
            eel.changeStatus("LOCKED")
            logger.debug("Stopped locking loop since we're done.")
            return

        # Continuous mode: keep the session alive and wait for the next pre-game.
        eel.changeStatus("LOCKED")
        showing_locked = True
        logger.debug("Agent locked; continuous mode keeps waiting for the next pre-game.")
        continue


@eel.expose
def try_lock(agent):
    """Start locking the named agent, or retarget the loop if one is already active."""
    global RUNNING, AGENT, AGENT_NAME, _SESSION_ID

    logger.debug("User requested to lock agent: %r", agent)

    if not isinstance(agent, str) or agent not in AGENT_CODES:
        logger.debug("Unknown agent requested: %r", agent)
        return error_alert("UNKNOWN AGENT", "PICK ONE FROM THE LIST", 3)

    # If Valorant isn't on, mock the user
    if not valorant_running():
        return error_alert("TURN VALORANT ON", "YOU CLOWN", 3)

    if RUNNING:  # Already polling: just switch what we're trying to lock.
        AGENT = AGENT_CODES[agent]
        AGENT_NAME = agent
        logger.debug("Agent changed to %s (%s)", agent, AGENT)
        return

    region_code = get_region()
    if not region_code:
        return error_alert("COULD NOT FIND REGION", "TRY LOGGING IN AGAIN", 5)

    try:
        logger.debug("Initializing a valclient instance...")
        client = Client(region=region_code)
    except ValueError as error:
        logger.error("Could not initialize valclient: %s", error)
        return error_alert("COULD NOT INITIALIZE", "A VALCLIENT", 5)
    except Exception as error:
        logger.error("Unexpected error initializing valclient: %s", error)
        return error_alert("COULD NOT INITIALIZE", str(error), 5)

    # Claim the session before activate(): it does network I/O, so another click can
    # arrive while it's in flight and must retarget instead of starting a second loop.
    _SESSION_ID += 1
    session_id = _SESSION_ID
    RUNNING = True
    AGENT = AGENT_CODES[agent]
    AGENT_NAME = agent

    logger.debug("Activating valclient instance...")
    try:
        client.activate()
    except Exception as error:
        logger.error("Exception occurred during valclient activation: %s", error)
        error_alert("COULD NOT ACTIVATE", "IS VALORANT RUNNING?", 5, session_id=session_id)
        return

    if not RUNNING or session_id != _SESSION_ID:
        logger.debug("Locking session was stopped during activation")
        return

    logger.debug("Activated valclient instance")
    _lock_loop(client, session_id)


@eel.expose
def open_instagram():
    webbrowser.open(INSTAGRAM)


@eel.expose
def open_github():
    webbrowser.open(GITHUB)


def find_chrome():
    """Return the path to Chrome, or None. Eel only opens a Chrome app window if it exists."""
    candidates = []
    for env_var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env_var)
        if base:
            candidates.append(os.path.join(base, r"Google\Chrome\Application\chrome.exe"))
    candidates.append(shutil.which("chrome"))

    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate

    try:
        import winreg
    except ImportError:
        return None

    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(
                hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
            ) as key:
                path = winreg.QueryValue(key, None)
        except OSError:
            continue
        if path and os.path.isfile(path):
            return path
    return None


def check_chrome_installed():
    logger.debug("Checking for chrome..")
    chrome_path = find_chrome()
    if chrome_path:
        logger.debug("Found chrome at %s", chrome_path)
        return True
    logger.debug("Could not find chrome. Launching with default browser.")
    return False


def main():
    """Initialise Eel with the web folder and open the app window."""
    eel.init(WEB_DIR)

    if check_chrome_installed():
        logger.debug("Starting eel with chrome")
        eel.start("index.html", size=SCREEN_DIMENSIONS, mode="chrome", port=0)
    else:
        logger.debug("Starting eel with default browser")
        eel.start("index.html", size=SCREEN_DIMENSIONS, mode="default", port=0)


if __name__ == "__main__":
    main()
