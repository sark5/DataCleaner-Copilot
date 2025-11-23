from fastapi import FastAPI, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from rules import analyze_csv


app = FastAPI(title="Mini Data-Cleaning Copilot")

# Enable CORS for React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import numpy as np

def replace_nan(obj):
    if isinstance(obj, float) and np.isnan(obj):
        return None
    if isinstance(obj, dict):
        return {k: replace_nan(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [replace_nan(v) for v in obj]
    return obj


@app.get("/")
def home():
    return {
        "message": "CSV Data Cleaner API is running!",
        "endpoints": {
            "POST /upload": "Upload CSV file",
            "POST /apply": "Apply selected fixes"
        }
    }


@app.post("/upload")
async def upload(file: UploadFile):

    df = pd.read_csv(
        file.file,
        keep_default_na=True,
        na_values=["", " ", "  ", "   ", "\t", "NA", "N/A", "null", "nan", "-", "--"],
        skipinitialspace=True
    )

    # Trim column names
    df.columns = [c.strip() for c in df.columns]

    # Trim each cell
    df = df.map(lambda x: x if not isinstance(x, str) else x.strip())


    # Convert empty strings to actual missing values
    df = df.replace({"": None})


    issues = analyze_csv(df)

    clean_preview = replace_nan(df.head(10).to_dict(orient="records"))
    clean_data = replace_nan(df.to_dict(orient="records"))
    clean_issues = replace_nan(issues)

    return {
      "status": "success",
      "issues_detected": len(clean_issues),
      "issues": clean_issues,
      "preview": clean_preview,
      "data": clean_data
}





@app.post("/apply")
async def apply_fixes(body: dict):

    df = pd.DataFrame(body["data"])
    fixes = body["fixes"]   # [{row, col, value}]

    for f in fixes:
        df.at[f["row"], f["col"]] = f["value"]

    return {"cleaned": df.to_dict(orient="records")}


@app.post("/export")
async def export_cleaned(body: dict):

    df = pd.DataFrame(body["data"])
    path = "cleaned.csv"
    df.to_csv(path, index=False)

    return FileResponse(path, media_type="text/csv", filename="cleaned.csv")
