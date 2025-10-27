import os
# from dotenv import load_dotenv
from nextcord.ext import commands
import BotCommands

def main():
    # load_dotenv()
    bot = commands.Bot()

    BotCommands.setup(bot)

    @bot.event
    async def on_ready():
        print(f'We have logged in as {bot.user}')

    bot.run(os.getenv("TOKEN", ""))

if __name__ == "__main__":
    main()
