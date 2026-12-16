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
    reader = csv.reader(file)
    for idx, row in enumerate(reader):
        if idx == 0:
            continue
        chunks.extend(split_into_chunk(row[1]))

# convert the list into Dataframe
df = pd.DataFrame(chunks, columns=["chunk"])


# generate embeddings
def get_embeddings(text):
    text = text.replace("\n", " ")
    response = client.embeddings.create(input=[text], model=embedding_model)

    vector = response.data[0].embedding
    return vector


# generate embeddings
print("Generating embeddings")
embeddings = []

for index, row in tqdm(df.iterrows()):
    embeddings.append(get_embeddings(row["chunk"]))

embedding_values = embeddings
df.insert(loc=1, column="embedding", value=embedding_values)

# add embedding column to the Dataframe
df["embedding"] = embeddings


QUESTION = "How many parameters does the LLaMA2 model have?"
question_embedding = get_embeddings(QUESTION)

# Calculate the cosine similarities
cosine_similarities = cosine_similarity([question_embedding], df["embedding"].tolist())

number_of_chunks_to_retrieve = 3


indices = np.argsort(cosine_similarities[0])[::-1][:number_of_chunks_to_retrieve]

try:
    # Formulating the system prompt and condition the model to answer only AI-related questions.
    system_prompt = (
        "You are an assistant and expert in answering questions from a chunks of content. "
        "Only answer AI-related question, else say that you cannot answer this question."
    )
    # Create a user prompt with the user's question
    prompt = (
        "Read the following informations that might contain the context you require to answer the question. You can use the informations starting from the <START_OF_CONTEXT> tag and end with the <END_OF_CONTEXT> tag. Here is the content:\n\n<START_OF_CONTEXT>\n{}\n<END_OF_CONTEXT>\n\n"
        "Please provide an informative and accurate answer to the following question based on the avaiable context. Be concise and take your time. \nQuestion: {}\nAnswer:"
    )
    # Add the retrieved pieces of text to the prompt.
    prompt = prompt.format("".join(df.chunk[indices]), QUESTION)

    res = client.chat.completions.create(
        model=model,
        temperature=0.0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )

    generated_response  = res.choices[0].message.content
    print(generated_response)


except Exception as e:
    print(f"An Error Occured: {e}")
