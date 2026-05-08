# FocusAI Browser Extension (Manifest V3)

Tracks active tab URL/title + tab switching rate and sends events to the local FocusAI backend.

## Load in Chrome/Brave

1. Open `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked**
4. Select the `browser_extension/` folder

## Configure

Click the extension icon and set **Backend URL** (default `http://127.0.0.1:8000`).

## Privacy

- No external network calls
- Sends only URL/title/domain and switching counters to your local backend

