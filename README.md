# Court Booking Bot — Setup Guide

This bot automatically books a court slot every week on the days you choose, at **7:59:30 PM PST**.

---

## Your Project Folder Should Look Like This

```
your-project/
├── main.py
├── tasks.py
├── settings.json
├── details.txt        ← days you want to book
├── start.sh
└── stop.sh
```

---

## Step 1 — Add Your Booking Days

Open `details.txt` and write the days you want the bot to run, one per line:

```
Monday
Wednesday
Saturday
```

That's it — no code changes needed. Just edit this file whenever you want to change the days.

---

## Step 2 — One-Time Setup (do this only once)

Open **Terminal** and run these commands one by one:

**Install Homebrew** (Mac package manager):
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Install Redis:**
```bash
brew install redis
```

**Install Python packages:**
```bash
pip install celery redis
```

**Allow the scripts to run:**
```bash
chmod +x start.sh stop.sh
```

---

## Step 3 — Start the Bot

Navigate to your project folder in Terminal, then run:

```bash
./start.sh
```

The bot is now running in the background. It will book a court every week on your chosen days at **7:59:30 PM PST**. You can close Terminal.

---

## Step 4 — Stop the Bot

When you want to stop it, run:

```bash
./stop.sh
```

---

## Checking if It's Working

To see what the bot is doing in real time:

```bash
# See booking activity:
tail -f logs/worker.log

# See the scheduler:
tail -f logs/beat.log
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Bot doesn't start | Run `brew services start redis` then try `./start.sh` again |
| Wrong days booking | Edit `details.txt` → stop with `./stop.sh` → start again with `./start.sh` |
| `permission denied` error | Run `chmod +x start.sh stop.sh` then try again |
| Browser doesn't open | Make sure Google Chrome is installed and up to date |