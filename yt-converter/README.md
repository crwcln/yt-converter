# 📺 YouTube Link Converter

Convert YouTube URLs into structured data — Title, Channel, Views, Thumbnail, and Duration — with a clean local web UI. Export to CSV or TSV for Google Sheets / Excel in one click.

![Python](https://img.shields.io/badge/python-3.8+-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Dependencies](https://img.shields.io/badge/dependencies-1-brightgreen?style=flat-square)

---

## Screenshot

```
┌─────────────┬──────────────────────────────────────────────────────────────────┐
│  Sidebar    │  Results Table                                                   │
│             │  ┌────────┬──────────────┬────────────┬───────┬──────────┬─────┐ │
│  API Key    │  │ Thumb  │ Title/Ch.    │ Link       │ Views │ Thumb URL│ Dur │ │
│  URLs       │  ├────────┼──────────────┼────────────┼───────┼──────────┼─────┤ │
│  Convert    │  │  [img] │ My Video     │ youtube... │ 1.2M  │ i.ytimg..│4:32 │ │
└─────────────┴──────────────────────────────────────────────────────────────────┘
```

---

## Features

- **Local web UI** — runs entirely on your machine, no data sent anywhere except YouTube's API
- **Bulk convert** — paste dozens of URLs at once, one per line
- **Drag & drop** — drop a `.txt` file of URLs directly onto the input
- **Saves your API key** — stored locally, never re-enter it again
- **Live URL counter** — detects valid YouTube URLs as you type
- **Export options** — Copy as TSV (paste into Google Sheets) or Download as CSV
- **All URL formats supported** — `youtube.com/watch`, `youtu.be`, `/shorts/`, `/embed/`

---

## Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/yt-converter.git
cd yt-converter
```

### 2. Install the one dependency

```bash
pip install requests
```

> Or use the requirements file:
> ```bash
> pip install -r requirements.txt
> ```

### 3. Get a free YouTube API key

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project (or select an existing one)
3. Search for **"YouTube Data API v3"** and click **Enable**
4. Go to **Credentials → Create Credentials → API Key**
5. Copy the key — you'll paste it into the app

> The free tier gives you **10,000 units/day** — each video lookup costs 1 unit, so you can convert up to 10,000 videos per day for free.

### 4. Run it

```bash
python app.py
```

Your browser opens automatically at `http://localhost:8765`.

---

## Usage

1. Paste your API key into **Step 1** and click **Save** (remembered for future sessions)
2. Paste YouTube URLs into **Step 2** — one per line, or drag a `.txt` file
3. Click **▶ Convert Links**
4. View results in the table, then **Copy TSV** or **Download CSV**

### Supported URL formats

```
https://www.youtube.com/watch?v=VIDEO_ID
https://youtu.be/VIDEO_ID
https://www.youtube.com/shorts/VIDEO_ID
https://www.youtube.com/embed/VIDEO_ID
```

---

## Output format

| Field | Description |
|---|---|
| **Title** | Video title |
| **Video Link** | Canonical `youtube.com/watch?v=` URL |
| **Channel Name** | Uploader channel name |
| **Views** | Raw view count |
| **Thumbnail Link** | Highest-quality thumbnail URL |
| **Video Length** | Duration in `H:MM:SS` or `M:SS` format |

---

## Project Structure

```
yt-converter/
├── app.py              # Main application (server + UI)
├── requirements.txt    # Python dependencies
├── .gitignore          # Ignores saved API key + cache files
└── README.md           # This file
```

---

## Privacy

- Your API key is saved to `~/.yt_converter_key` on your local machine only
- No data is sent anywhere except YouTube's official Data API v3
- The app runs entirely locally — nothing is hosted or logged remotely

---

## License

MIT — do whatever you want with it.
