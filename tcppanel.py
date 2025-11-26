import os
import json
import logging
import asyncio
import aiohttp
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, ContextTypes, filters
from datetime import datetime
import time

# Bot Configuration
BOT_TOKEN = "8500852701:AAF5cKxS_ttpiErOhsGeOUknAZ4njSFMxAg"
ADMIN_IDS = [6710024903]  # Replace with your admin user IDs
API_UID = "4277225734"
API_PASSWORD = "ZAXYGOJO-L1NTWUZIM-CODERRR"
DATA_FILE = "all_data.json"

# Initialize logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Load data from JSON file
def load_data():
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error loading data: {e}")
    
    # Default data structure
    return {
        'friends': [],
        'removed': [],
        'bot_stats': {
            'start_time': datetime.now().isoformat(),
            'total_commands': 0,
            'last_activity': datetime.now().isoformat()
        }
    }

# Save data to JSON file
def save_data():
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(user_data, f, indent=4)
    except Exception as e:
        logger.error(f"Error saving data: {e}")

# Initialize user_data
user_data = load_data()

class LoadingUI:
    @staticmethod
    async def show_loading(update: Update, context: ContextTypes.DEFAULT_TYPE, message: str = "Processing..."):
        """Show loading animation"""
        loading_msg = await update.message.reply_text("🔄 " + message)
        
        # Simulate loading animation
        dots = ["", ".", "..", "..."]
        for i in range(4):
            await asyncio.sleep(0.5)
            try:
                await context.bot.edit_message_text(
                    chat_id=update.effective_chat.id,
                    message_id=loading_msg.message_id,
                    text=f"🔄 {message}{dots[i]}"
                )
            except:
                pass
        
        return loading_msg

    @staticmethod
    async def update_with_success(loading_msg, success_message: str):
        """Update loading message with success"""
        await loading_msg.edit_text(f"✅ {success_message}")

    @staticmethod
    async def update_with_error(loading_msg, error_message: str):
        """Update loading message with error"""
        await loading_msg.edit_text(f"❌ {error_message}")

def admin_only(func):
    """Decorator to restrict commands to admin only"""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        if update.effective_user.id not in ADMIN_IDS:
            await update.message.reply_text("🚫 *Access Denied*\n\nThis bot is for administrators only.", parse_mode='Markdown')
            return
        return await func(update, context, *args, **kwargs)
    return wrapper

def update_stats():
    """Update bot statistics"""
    user_data['bot_stats']['total_commands'] += 1
    user_data['bot_stats']['last_activity'] = datetime.now().isoformat()
    save_data()

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("🚫 *Access Denied*\n\nThis bot is for administrators only.", parse_mode='Markdown')
        return
    
    update_stats()
    
    welcome_text = """
✨ *Welcome to Friend Management Bot* ✨

🤖 *Bot Controls:*
├── /start - Start the bot
├── /help - Show help menu
├── /add <region> <uid> - Add friend
├── /remove <region> <uid> - Remove friend
├── /status - Bot status & ping
└── /list - Show friends list

💫 *Managed by Administrators Only*
    """
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("🚫 *Access Denied*\n\nThis bot is for administrators only.", parse_mode='Markdown')
        return
    
    update_stats()
    
    help_text = """
🛠 *Friend Management Bot - Help Guide* 🛠

📋 *Available Commands:*
• `/start` - Initialize the bot
• `/help` - Show this help message
• `/add <region> <uid>` - Send friend request
• `/remove <region> <uid>` - Remove friend
• `/status` - Check bot status & performance
• `/list` - View all friends & removed list

🎯 *Usage Examples:*
• `/add IND 1234567890`
• `/remove EU 9876543210`

🌍 *Supported Regions:* IND, EU, NA, etc.

⚡ *Quick Tips:*
• Use correct region codes
• UID must be numeric
• Only admins can use commands
    """
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

@admin_only
async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /add command"""
    update_stats()
    
    if len(context.args) != 2:
        await update.message.reply_text("❌ *Invalid Format*\n\nUsage: `/add <region> <uid>`\nExample: `/add IND 1234567890`", parse_mode='Markdown')
        return
    
    region, uid = context.args[0].upper(), context.args[1]
    
    # Validate UID
    if not uid.isdigit():
        await update.message.reply_text("❌ *Invalid UID*\n\nUID must contain only numbers!", parse_mode='Markdown')
        return
    
    loading_msg = await LoadingUI.show_loading(update, context, "Sending friend request")
    
    try:
        # API call to add friend
        url = f"https://friendapi-gilt.vercel.app/add_friend?uid={API_UID}&password={API_PASSWORD}&player_id={uid}&server_name={region}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=30) as response:
                result = await response.json()
                
                if result.get('status') == 'success':
                    # Add to friends list
                    friend_data = {
                        'uid': uid,
                        'region': region,
                        'nickname': result.get('nickname', 'Unknown'),
                        'level': result.get('level', 0),
                        'likes': result.get('likes', 0),
                        'added_at': datetime.now().isoformat()
                    }
                    
                    # Remove from removed list if exists
                    user_data['removed'] = [f for f in user_data['removed'] if f['uid'] != uid]
                    
                    # Add to friends list
                    user_data['friends'] = [f for f in user_data['friends'] if f['uid'] != uid]
                    user_data['friends'].append(friend_data)
                    save_data()
                    
                    success_msg = f"""
✅ *Friend Added Successfully!*

👤 *Player Info:*
├─ 🆔 UID: `{uid}`
├─ 🌍 Region: `{region}`
├─ 🎮 Nickname: `{result.get('nickname', 'Unknown')}`
├─ ⭐ Level: `{result.get('level', 0)}`
├─ ❤️ Likes: `{result.get('likes', 0)}`
└─ 🕐 Time: `{result.get('time', 'Unknown')}`
                    """
                    await LoadingUI.update_with_success(loading_msg, success_msg)
                else:
                    error_msg = f"❌ Failed to add friend. API returned: {result.get('status', 'unknown error')}"
                    await LoadingUI.update_with_error(loading_msg, error_msg)
                    
    except Exception as e:
        error_msg = f"❌ API Error: {str(e)}"
        await LoadingUI.update_with_error(loading_msg, error_msg)

@admin_only
async def remove_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /remove command"""
    update_stats()
    
    if len(context.args) != 2:
        await update.message.reply_text("❌ *Invalid Format*\n\nUsage: `/remove <region> <uid>`\nExample: `/remove IND 1234567890`", parse_mode='Markdown')
        return
    
    region, uid = context.args[0].upper(), context.args[1]
    
    # Validate UID
    if not uid.isdigit():
        await update.message.reply_text("❌ *Invalid UID*\n\nUID must contain only numbers!", parse_mode='Markdown')
        return
    
    loading_msg = await LoadingUI.show_loading(update, context, "Removing friend")
    
    try:
        # API call to remove friend
        url = f"https://friendapi-gilt.vercel.app/remove_friend?uid={API_UID}&password={API_PASSWORD}&player_id={uid}&server_name={region}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=30) as response:
                result = await response.json()
                
                if result.get('status') == 'success':
                    # Move from friends to removed list
                    friend_to_remove = None
                    for friend in user_data['friends']:
                        if friend['uid'] == uid:
                            friend_to_remove = friend
                            break
                    
                    if friend_to_remove:
                        user_data['friends'] = [f for f in user_data['friends'] if f['uid'] != uid]
                        friend_to_remove['removed_at'] = datetime.now().isoformat()
                        user_data['removed'].append(friend_to_remove)
                        save_data()
                    
                    success_msg = f"""
✅ *Friend Removed Successfully!*

👤 *Player Info:*
├─ 🆔 UID: `{uid}`
├─ 🌍 Region: `{region}`
├─ 🎮 Nickname: `{result.get('nickname', 'Unknown')}`
├─ ⭐ Level: `{result.get('level', 0)}`
├─ ❤️ Likes: `{result.get('likes', 0)}`
└─ 🕐 Time: `{result.get('time', 'Unknown')}`
                    """
                    await LoadingUI.update_with_success(loading_msg, success_msg)
                else:
                    error_msg = f"❌ Failed to remove friend. API returned: {result.get('status', 'unknown error')}"
                    await LoadingUI.update_with_error(loading_msg, error_msg)
                    
    except Exception as e:
        error_msg = f"❌ API Error: {str(e)}"
        await LoadingUI.update_with_error(loading_msg, error_msg)

@admin_only
async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command"""
    update_stats()
    
    loading_msg = await LoadingUI.show_loading(update, context, "Checking bot status")
    
    # Calculate ping
    start_time = time.time()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get('https://api.telegram.org', timeout=10) as response:
                ping = round((time.time() - start_time) * 1000, 2)
    except:
        ping = "Timeout"
    
    # Bot statistics
    start_time = datetime.fromisoformat(user_data['bot_stats']['start_time'])
    uptime = datetime.now() - start_time
    
    status_text = f"""
📊 *Bot Status & Statistics*

⚡ *Performance:*
├─ 🏓 Ping: `{ping}ms`
├─ ⏰ Uptime: `{str(uptime).split('.')[0]}`
├─ 📈 Total Commands: `{user_data['bot_stats']['total_commands']}`
└─ 🔄 Last Activity: `{datetime.fromisoformat(user_data['bot_stats']['last_activity']).strftime('%Y-%m-%d %H:%M:%S')}`

👥 *Friend Management:*
├─ 🤝 Current Friends: `{len(user_data['friends'])}`
├─ 🗑 Removed Friends: `{len(user_data['removed'])}`
└─ 💾 Data File: `{DATA_FILE}`

🎯 *Bot Info:*
├─ 🤖 Status: `Online & Running`
├— 🔐 Access: `Admin Only`
└— 🛠 Version: `1.0.0`
    """
    
    await loading_msg.edit_text(status_text, parse_mode='Markdown')

@admin_only
async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /list command"""
    update_stats()
    
    loading_msg = await LoadingUI.show_loading(update, context, "Generating friends list")
    
    # Current Friends
    friends_text = "🤝 *Current Friends List:*\n"
    if user_data['friends']:
        for i, friend in enumerate(user_data['friends'][:50], 1):  # Limit to 50 to avoid message too long
            friends_text += f"{i}. `{friend['uid']}` - {friend['region']} - {friend['nickname']} (Lvl {friend['level']})\n"
        if len(user_data['friends']) > 50:
            friends_text += f"\n... and {len(user_data['friends']) - 50} more friends"
    else:
        friends_text += "No friends added yet.\n"
    
    # Removed Friends
    removed_text = "\n🗑 *Recently Removed Friends:*\n"
    if user_data['removed']:
        for i, removed in enumerate(user_data['removed'][-10:], 1):  # Last 10 removed
            removed_text += f"{i}. `{removed['uid']}` - {removed['region']} - {removed['nickname']}\n"
    else:
        removed_text += "No friends removed yet.\n"
    
    list_text = friends_text + removed_text
    list_text += f"\n📊 *Summary:* Friends: {len(user_data['friends'])} | Removed: {len(user_data['removed'])}"
    
    await loading_msg.edit_text(list_text, parse_mode='Markdown')

def main():
    """Start the bot"""
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("add", add_command))
    application.add_handler(CommandHandler("remove", remove_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("list", list_command))
    
    # Start bot
    print("🤖 Friend Management Bot Started!")
    print("📍 Bot is running...")
    print(f"📁 Data will be saved in: {DATA_FILE}")
    
    application.run_polling()

if __name__ == '__main__':
    main()