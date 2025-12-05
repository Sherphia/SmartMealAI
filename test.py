from google.genai import types
from google import genai

# Initialize the Gemini client
client = genai.Client(api_key="api_key")  # replace with your actual API key

# Path to your test image
img_path = "food.jpg"  # put any image file in the same folder

# Read the image
with open(img_path, "rb") as f:
    img_bytes = f.read()

# Prepare the prompt
prompt = ("Here is a photograph of food. Based solely on visual appearance — color, texture, signs of spoilage like discoloration, mold, bruises — "
          "tell me whether the food appears FRESH or SPOILED. Respond with only 'FRESH' or 'SPOILED' and a short explanation.")

# Call Gemini API
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=[
        types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
        prompt
    ],
    config=types.GenerateContentConfig(response_mime_type="text/plain")
)

# Print the result
print("Gemini response:")
print(response.text.strip())
