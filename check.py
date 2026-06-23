import os
from dotenv import load_dotenv
load_dotenv()
  # check if it's working:
print("Your key is:", os.getenv("WATSONX_API_KEY"))