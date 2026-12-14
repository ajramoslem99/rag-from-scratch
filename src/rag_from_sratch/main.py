import csv
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI
from sklearn.metrics.pairwise import cosine_similarity
from tqdm import tqdm

load_dotenv()
client = OpenAI()
model = "gpt-4o-mini"
embedding_model = "text-embedding-3-small"


# split the input text into chunks of specified size
def split_into_chunk(text, chunk_size=1024):
    chunks = []

    for i in range(0, len(text), chunk_size):
        chunks.append(text[i : i + chunk_size])

    return chunks


# read a csv file and split  the content field into chunk

chunks = []
csv_path = Path(__file__).resolve().with_name("llama-article.csv")
with csv_path.open(mode="r", encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)
    for row in reader:
        chunks.extend(split_into_chunk(row["content"]))

# convert the list into Dataframe
df = pd.DataFrame(chunks, columns=["chunk"])


# generate embeddings
def get_embeddings(text):
    text = text.replace("\n", "")
    response = client.embeddings.create(input=[text], model=embedding_model)

    vector = response.data[0].embedding
    return vector


# generate embeddings
# print("Generating embeddings")
embeddings = []

for chunk in tqdm(df["chunk"]):
    embeddings.append(get_embeddings(chunk))

# add embedding column to the Dataframe
df["embedding"] = embeddings


QUESTION = "How many parameters does LLama 2  has?"
question_embedding = get_embeddings(QUESTION)

# Calculate the cosine similarities
cosine_similarities = cosine_similarity([question_embedding], df["embedding"].tolist())

number_of_chunks_to_retrieve = 3



