# 🎬 Multfilmlar Bot

Telegram bot for sharing and managing films/movies database. This bot allows users to browse, search, and manage film collections.

## 📋 Features

- View film catalog
- Search films by name
- Track film views
- Admin panel for managing films
- SQLite database for persistent storage

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/Multfilmlar-bot.git
cd Multfilmlar-bot
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file from `.env.example`:
```bash
cp .env.example .env
```

5. Update `.env` with your credentials:
```
BOT_TOKEN=your_telegram_bot_token_here
ADMIN_ID=your_telegram_user_id_here
DB_PATH=kino.baza
```

## 🤖 Getting Your Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the instructions to create a new bot
4. Copy the token and paste it in `.env` file

## 📱 Getting Your Admin ID

1. Send a message to your bot
2. Open browser: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Find your `from.id` value and add it to `.env`

## ▶️ Running the Bot

```bash
python Kino.py
```

## 📁 Project Structure

```
Multfilmlar-bot/
├── Kino.py           # Main bot script
├── kino.baza         # SQLite database
├── requirements.txt  # Python dependencies
├── .env              # Environment variables (not in git)
├── .env.example      # Example env file
├── .gitignore        # Git ignore rules
└── README.md         # This file
```

## 🔒 Security

- Never commit `.env` file to git
- Keep your `BOT_TOKEN` secret
- Use `.env.example` as a template for other developers

## 📝 License

This project is open source.

## 👨‍💻 Author

Created for managing film/movie collections in Telegram.

---

**Note:** Make sure to set up your `.env` file before running the bot.
