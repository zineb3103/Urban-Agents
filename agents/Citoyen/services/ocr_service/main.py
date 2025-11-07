from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from ocr_extractor import OcrExtractor

app = FastAPI()
ocr = OcrExtractor()

# (optionnel) autoriser frontend externe
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à restreindre en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/extract")
async def extract_coordinates(file: UploadFile = File(...)):
    try:
        coords = ocr.extract(file.file, filename=file.filename)
        return {"coordinates": coords}
    except Exception as e:
        return {"error": str(e)}
