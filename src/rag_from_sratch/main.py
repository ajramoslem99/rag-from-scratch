from dotenv import load_dotenv
from openai import OpenAI
from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm
from sklearn.metrics.pairwise import cosine_similarity


load_dotenv()
client  = OpenAI()
model = "gpt-4o-mini"
embedding_model = "text-embedding-3-small"

# split the input text into chunks of specified size
def split_into_chunk(text, chunk_size=1024):
    chunks  = []

    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i +chunk_size])

    return chunks
        


