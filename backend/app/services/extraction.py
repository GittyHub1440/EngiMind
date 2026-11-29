
import fitz
import pandas as pd
from pathlib import Path


def extract_text(file_path):

    file_path = Path(file_path)
    extension = file_path.suffix.lower()

    extracted_pages = []

    if extension == ".pdf":

        with fitz.open(file_path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                content = page.get_text("text").strip()

                if content:
                    extracted_pages.append({
                        "content": content,
                        "page_number": page_number
                    })

    elif extension == ".txt":

        content = file_path.read_text(
            encoding="utf-8-sig"
        ).strip()

        if content:
            extracted_pages.append({
                "content": content,
                "page_number": None
            })

    elif extension == ".csv":

        dataframe = pd.read_csv(file_path)

        for _, row in dataframe.iterrows():

            content = "\n".join(
                f"{column}: {value}"
                for column, value in row.items()
                if pd.notna(value)
            )

            if content.strip():
                extracted_pages.append({
                    "content": content,
                    "page_number": None
                })

    else:
        raise ValueError("Unsupported file format")

    if not extracted_pages:
        raise ValueError("No readable text found in document")

    return extracted_pages
