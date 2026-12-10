"""Smoke-test the static village with Python 3 and agent-browser (Chromium)."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Thread
from urllib.parse import urlsplit
from uuid import uuid4


VILLAGE = Path(__file__).resolve().parents[1]
HOUSES = (
    "Hearthside Bakery",
    "Peppermint Post",
    "Gumdrop Toy Shop",
    "Starlight Observatory",
)
LIGHTS = "Village lights"
PAUSE = "Pause snowfall"
RESUME = "Resume snowfall"
CLOSE = "Close visit"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass


class Browser:
    def __init__(self):
        session = f"gingerbread-qa-{uuid4().hex[:12]}"
        self.command = ["agent-browser", "--session", session, "--json"]
        self.environment = os.environ.copy()
        # Viewport emulation requires standalone Chromium, not Factory's in-app browser pane.
        for variable in ("AGENT_BROWSER_CDP", "AGENT_BROWSER_SESSION", "FACTORY_DESKTOP_CDP_PORT"):
            self.environment.pop(variable, None)

    def run(self, *args, source=None):
        process = subprocess.run(
            [*self.command, *map(str, args)], input=source, capture_output=True,
            text=True, timeout=30, env=self.environment,
        )
        try:
            result = json.loads(process.stdout)
        except json.JSONDecodeError:
            result = {}
        check(
            process.returncode == 0 and result.get("success"),
            f"agent-browser {' '.join(map(str, args))}: "
            f"{result.get('error') or process.stderr or process.stdout}",
        )
        return result["data"]

    def evaluate(self, expression):
        return self.run("eval", "--stdin", source=expression).get("result")

    def wait(self, expression):
        self.run("wait", "--timeout", 4000, "--fn", expression)

    def ref(self, role, name):
        snapshot = self.run("snapshot")
        refs = [
            ref for ref, node in snapshot["refs"].items()
            if node["role"] == role and node.get("name") == name
        ]
        check(len(refs) == 1, f"Expected one {role} named {name!r}; got:\n{snapshot['snapshot']}")
        return f"@{refs[0]}"

    def click(self, name):
        self.run("click", self.ref("button", name))

    def press(self, key):
        self.run("press", key)

    def focus_by_tab(self, name):
        self.ref("button", name)
        for _ in range(12):
            if self.evaluate(ACTIVE_NAME) == name:
                return
            self.press("Tab")
        check(self.evaluate(ACTIVE_NAME) == name, f"Tab did not reach {name!r}")

    def screenshot(self, path, *args):
        if path:
            self.run("screenshot", *args, path)


ACTIVE_NAME = """(() => {
    const el = document.activeElement;
    return (el.getAttribute('aria-label') || el.innerText || '').trim();
})()"""

GLOW = """[...document.querySelectorAll('.house-glow')].map(
    el => Number(getComputedStyle(el).opacity)
)"""

SNOW = """document.getAnimations().filter(
    animation => animation.effect?.target?.matches('.snowflake')
)"""
SNOW_RUNNING = f"{SNOW}.some(animation => animation.playState === 'running')"

OPEN_DIALOG = "document.querySelector('dialog[open]')"
VISIBLE_FOCUS = """document.activeElement.matches(':focus-visible')
    && getComputedStyle(document.activeElement).outlineStyle !== 'none'"""


def audit(browser, state):
    data = browser.run("a11y", "--tags", "wcag2a,wcag2aa,wcag21a,wcag21aa")
    counts = data["counts"]
    check(counts["passes"] > 0, f"axe did not apply any checks to {state}: {counts}")
    check(counts["violations"] == 0, f"axe violations on {state}: {data['violations']}")
    print(f"PASS axe {data['axeVersion']}, {state}: {counts['passes']} passed, "
          f"{counts['violations']} violations, {counts['incomplete']} incomplete")


def check_viewport(browser, width, height):
    viewport = browser.evaluate("""({
        width: innerWidth,
        height: innerHeight,
        documentWidth: document.documentElement.scrollWidth,
        bodyWidth: document.body.scrollWidth
    })""")
    check((viewport["width"], viewport["height"]) == (width, height),
          f"Wrong viewport: {viewport}, expected {width}x{height}")
    check(max(viewport["documentWidth"], viewport["bodyWidth"]) <= width,
          f"Page overflows horizontally: {viewport}")


def check_lights(browser):
    def check_state(pressed, label):
        browser.ref("button", LIGHTS)
        state = browser.evaluate("""(() => {
            const button = document.querySelector('#lights-toggle');
            const indicator = button.querySelector('.setting-state');
            return [button.getAttribute('aria-pressed'),
                    indicator.getClientRects().length ? indicator.innerText.trim() : ''];
        })()""")
        check(state[0] == pressed and state[1].casefold() == label.casefold(),
              f"Unexpected Village lights state: {state}")

    check_state("true", "On")
    browser.wait(f"{GLOW}.some(opacity => opacity > 0.5)")
    on = browser.evaluate(GLOW)
    check(len(on) >= len(HOUSES) and all(value > 0.5 for value in on),
          f"Expected illuminated artwork for the houses: {on}")

    browser.click(LIGHTS)
    check_state("false", "Off")
    browser.wait(f"{GLOW}.every(opacity => opacity < 0.5)")
    off = browser.evaluate(GLOW)
    check(len(off) == len(on) and all(dark < lit for dark, lit in zip(off, on)),
          f"House artwork did not dim: on={on}, off={off}")

    check(browser.evaluate("document.activeElement.id === 'lights-toggle'"),
          "Clicked lights control lost focus")
    browser.press("Space")
    check_state("true", "On")
    browser.wait(f"JSON.stringify({GLOW}) === JSON.stringify({json.dumps(on)})")
    print("PASS lights: pointer off, Space on, visible house glows dimmed and restored")


def check_snow(browser):
    check(not browser.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"),
          "Normal-motion test started with reduced motion enabled")
    browser.wait(SNOW_RUNNING)
    browser.click(PAUSE)
    browser.ref("button", RESUME)
    browser.wait(f"!{SNOW_RUNNING}")
    browser.click(RESUME)
    browser.ref("button", PAUSE)
    browser.wait(SNOW_RUNNING)
    print("PASS snowfall: pauses and resumes actual snow animations")


def check_mobile_snow_label(browser, name):
    browser.ref("button", name)
    check(browser.evaluate("""(() => {
        const button = document.querySelector('#snow-toggle');
        const label = document.createRange();
        label.selectNodeContents(button.querySelector('span'));
        const lines = label.getClientRects();
        const bounds = button.getBoundingClientRect();
        return lines.length === 1 && lines[0].left >= bounds.left
            && lines[0].right <= bounds.right && bounds.left >= 0
            && bounds.right <= innerWidth;
    })()"""), f"{name} wraps or clips at the mobile viewport")


def visit(browser, house, *, keyboard=False, mobile=False, screenshot=None):
    opener = f"Visit {house}"
    if keyboard:
        browser.focus_by_tab(opener)
        check(browser.evaluate(VISIBLE_FOCUS), f"{opener} focus has no visible outline")
        browser.press("Enter")
    else:
        browser.click(opener)

    browser.wait(f"{OPEN_DIALOG} !== null")
    snapshot = browser.run("snapshot")["snapshot"]
    check(f'- dialog "{house}"' in snapshot, f"Missing labelled dialog for {house}:\n{snapshot}")
    check(browser.evaluate(f"""(() => {{
        const opener = document.querySelector('button[aria-label="{opener}"]');
        const id = opener?.getAttribute('aria-controls');
        return id && document.getElementById(id) === {OPEN_DIALOG}
            && document.querySelectorAll(`#${{CSS.escape(id)}}`).length === 1;
    }})()"""), f"{opener} does not control its uniquely identified dialog")
    browser.ref("button", CLOSE)
    check(browser.evaluate(f"{OPEN_DIALOG}.matches(':modal')"), f"{house} did not open modally")
    check(browser.evaluate(ACTIVE_NAME) == CLOSE, f"{house} did not focus Close visit")
    detail = browser.evaluate(f"""{OPEN_DIALOG}.innerText.split('\\n')
        .map(line => line.trim()).filter(line => line && line !== {json.dumps(house)}
            && line !== {json.dumps(CLOSE)}).join(' ')""")
    check(detail, f"{house} showed no visit details beyond its name")

    if keyboard:
        check(browser.evaluate(VISIBLE_FOCUS), f"{house} close button has no visible focus outline")
        for key in ("Tab", "Shift+Tab"):
            stayed_inside = False
            for _ in range(2):
                browser.press(key)
                inside = browser.evaluate(f"{OPEN_DIALOG}.contains(document.activeElement)")
                check(inside or browser.evaluate("document.activeElement === document.body"),
                      f"{key} moved focus into the background behind {house}")
                stayed_inside |= inside
            check(stayed_inside, f"{key} never returned focus to {house}")
        browser.press("Escape")
    else:
        if mobile:
            check(browser.evaluate(f"""(() => {{
                const r = {OPEN_DIALOG}.getBoundingClientRect();
                return r.left >= 0 && r.right <= innerWidth && r.top >= 0
                    && r.bottom <= innerHeight;
            }})()"""), f"{house} dialog does not fit the mobile viewport")
            audit(browser, "mobile visit")
            browser.screenshot(screenshot)
        browser.click(CLOSE)

    browser.wait(f"{OPEN_DIALOG} === null")
    browser.wait(f"{ACTIVE_NAME} === {json.dumps(opener)}")
    return detail


def check_resources(browser, url):
    requests = browser.run("network", "requests")["requests"]
    origin = urlsplit(url).netloc
    remote = [request["url"] for request in requests
              if not request["url"].startswith("data:")
              and urlsplit(request["url"]).netloc != origin]
    failed = [(request["url"], request.get("status")) for request in requests
              if not 200 <= (request.get("status") or 0) < 400]
    loaded = {request.get("resourceType") for request in requests}
    check(not remote, f"Page made non-local requests: {remote}")
    check(not failed, f"Failed browser requests: {failed}")
    check({"Document", "Stylesheet", "Script"} <= loaded, f"Missing expected asset types: {loaded}")
    check(not browser.evaluate("""[...document.images].filter(img =>
        img.loading !== 'lazy' && (!img.complete || img.naturalWidth === 0)).map(img => img.src)
    """), "An eager page image failed to load")
    errors = browser.run("errors")["errors"]
    logs = browser.run("console")["messages"]
    bad_logs = [log for log in logs if log["type"] in {"warn", "warning", "error"}]
    check(not errors and not bad_logs, f"Page errors: {errors}; console warnings/errors: {bad_logs}")
    print(f"PASS resources: {len(requests)} successful local requests, no page errors or console warnings")


def run_checks(browser, url, screenshots):
    browser.run("open", "about:blank")
    browser.run("set", "viewport", 1366, 768)
    browser.run("network", "requests", "--clear")
    browser.run("open", url)
    browser.run("wait", "--load", "load")
    check_viewport(browser, 1366, 768)
    audit(browser, "desktop village")
    browser.screenshot(screenshots / "desktop-village.png" if screenshots else None, "--full")
    check_lights(browser)
    check_snow(browser)

    descriptions = {
        house: visit(browser, house, keyboard=index == 0) for index, house in enumerate(HOUSES)
    }
    check(len(set(descriptions.values())) == len(HOUSES), f"Visit details were reused: {descriptions}")
    print("PASS four distinct labelled visits: Tab + Enter, modal focus, Escape, pointer close, focus return")

    browser.run("set", "media", "reduced-motion")
    browser.wait(f"!{SNOW_RUNNING}")
    browser.run("set", "viewport", 390, 844)
    browser.run("open", url)
    browser.run("wait", "--load", "load")
    check_viewport(browser, 390, 844)
    check(browser.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"),
          "Reduced-motion emulation did not take effect")
    check(browser.evaluate(f"!{SNOW_RUNNING}"),
          "Snow animates despite an initial reduced-motion preference")
    check_mobile_snow_label(browser, RESUME)
    browser.click(RESUME)
    browser.wait(SNOW_RUNNING)
    check_mobile_snow_label(browser, PAUSE)
    browser.click(PAUSE)
    browser.wait(f"!{SNOW_RUNNING}")
    check_mobile_snow_label(browser, RESUME)
    print("PASS reduced motion: snowfall stops on preference change, starts paused on load, "
          "and runs only after explicit resume")
    visit(browser, HOUSES[-1], mobile=True,
          screenshot=screenshots / "mobile-visit.png" if screenshots else None)
    print("PASS layout: no horizontal overflow at 1366x768 or 390x844; "
          "mobile visit fits and snowfall control labels stay on one line")
    check_resources(browser, url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path, help="optional desktop/mobile PNG output directory")
    args = parser.parse_args()
    if not shutil.which("agent-browser"):
        parser.error("agent-browser with Chromium is required")
    if not (VILLAGE / "index.html").is_file():
        parser.error(f"missing static entry point: {VILLAGE / 'index.html'}")
    screenshots = args.screenshots.resolve() if args.screenshots else None
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)

    handler = partial(QuietHandler, directory=str(VILLAGE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        port = server.server_address[1]
        server_thread = Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        browser = Browser()
        try:
            run_checks(browser, f"http://127.0.0.1:{port}/", screenshots)
        finally:
            try:
                browser.run("close")
            except (AssertionError, subprocess.TimeoutExpired) as error:
                print(f"Browser cleanup failed: {error}", file=sys.stderr)
            server.shutdown()
            server_thread.join()


if __name__ == "__main__":
    main()
