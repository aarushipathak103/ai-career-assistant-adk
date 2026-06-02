# app/main.py

from fastapi import FastAPI, UploadFile, File
import shutil
from app.parser import parse_resume

app = FastAPI()


@app.get("/")
def home():
    return {"message": "AutoApply AI Backend Running"}


@app.post("/upload-resume/")
async def upload_resume(file: UploadFile = File(...)):

    file_path = f"resumes/{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    parsed_data = parse_resume(file_path)

    return parsed_data