import os
import io
import nextcord
from nextcord.ext import commands
from typing import Optional
from GenerateImage import generate_quote_image

GUILD_ID = int(os.getenv("GUILD_ID", "0"))

class Commands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    """The main bot command."""
    @nextcord.slash_command(guild_ids=[GUILD_ID], description="Says the quote provided.")
    async def quote(
        self,
        interaction: nextcord.Interaction,
        quote: str = nextcord.SlashOption(
            name="quote",
            description="The quote to use.",
            required=True
        ),
        name: str = nextcord.SlashOption(
            name="name",
            description="The name of the person who said the quote.",
            required=True
        ),
        image: Optional[nextcord.Attachment] = nextcord.SlashOption(
            name="image",
            description="Image attachment.",
            required=True
        ),
        size: int = nextcord.SlashOption(
            name="size",
            description="Width of the generated image in pixels (height is auto-calculated). Default is 1200.",
            required=False,
            default=1200
        )
    ):
        # Validate image attachment
        ctype = getattr(image, "content_type", "") or ""
        if not ctype.startswith("image/"):
            await interaction.response.send_message("Please upload a valid image file.", ephemeral=True)
            return

        # Process the command
        await interaction.response.defer()
        img_bytes = await image.read()

        # Generate the quote image
        try:
            out_bytes = generate_quote_image(img_bytes, quote, name, size=size)
        except Exception as e:
            await interaction.followup.send(f"Image generation failed: {e}", ephemeral=True)
            return

        # Send the resulting image back to the user
        file = nextcord.File(io.BytesIO(out_bytes), filename="quote.png")
        await interaction.followup.send(file=file)

def setup(bot):
    bot.add_cog(Commands(bot))
