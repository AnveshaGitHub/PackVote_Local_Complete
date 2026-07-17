from dotenv import load_dotenv
import os

load_dotenv()

groq_key = os.getenv("GROQ_API_KEY")
opentripmap_key = os.getenv("OPENTRIPMAP_KEY")

print(groq_key)  # optional test