# Gingerbread Village

Take a snowy stroll down Candy Cane Lane at Factory Guildmas Stop O. The four houses have their own stories, from the Hearthside Bakery to the Starlight Observatory.

## Preview locally

From the repository root, with Python 3 installed:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory gingerbread
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). If you downloaded just this folder, run `python3 -m http.server 8000 --bind 127.0.0.1` from inside the folder instead. Use another port if 8000 is busy. Stop the server with Ctrl+C.

The village uses plain HTML, CSS, JavaScript, and local SVG illustrations. There is no install step, build step, or external runtime dependency. Use a current browser for the native visit dialogs.

## Look around

- Toggle **Village lights** to turn the windows on or off.
- Use **Pause snowfall** or **Resume snowfall** to change the snow. If your system prefers reduced motion, snowfall starts paused.
- Choose **Visit** at any house. Use the close button or Escape to return to the village and the same house’s Visit button.

## Run the browser checks

From the repository root:

```sh
python3 gingerbread/tests/browser_check.py
```

The checks require Python 3 and [`agent-browser`](https://agent-browser.dev/) with Chromium. They start their own loopback server and browser session. Neither tool is required to use the village.
