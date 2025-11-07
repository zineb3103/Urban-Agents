import pandas as pd
import numpy as np
import re
from typing import List, Tuple
from operator import itemgetter
from paddleocr import PaddleOCR
from PIL import Image
from pdf2image import convert_from_bytes
import os

class OcrExtractor:
    def __init__(self, lang="fr", min_score=0.85):
        self.ocr_model = PaddleOCR(use_angle_cls=True, lang=lang)
        self.min_score = min_score

    def extract(self, file,filename: str = None) -> List[Tuple[float, float]]:
        name = filename.lower() if filename else "unknown"
        if name.endswith(".pdf"):
            return self.extract_from_pdf(file)
        elif name.endswith(".csv"):
            return self.extract_from_csv(file)
        elif name.endswith((".jpg", ".jpeg", ".png")):
            return self.extract_from_image(file)
        else:
            raise ValueError("Format de fichier non pris en charge")

    def extract_from_csv(self, file) -> List[Tuple[float, float]]:
        df = pd.read_csv(file)
        if {"latitude", "longitude"}.issubset(df.columns):
            return df[["latitude", "longitude"]].values.tolist()
        elif {"lat", "lon"}.issubset(df.columns):
            return df[["lat", "lon"]].values.tolist()
        raise ValueError("Le fichier CSV ne contient pas de colonnes valides.")

    def extract_from_image(self, file) -> List[Tuple[float, float]]:
        image = Image.open(file).convert("RGB")
        image_np = np.array(image)
        return self._extract_from_ocr_result(self.ocr_model.ocr(image_np))

    def extract_from_pdf(self, file) -> List[Tuple[float, float]]:
        pdf_bytes = file.read()
        images = convert_from_bytes(pdf_bytes, dpi=300)
        coords = []
        for image in images:
            image_np = np.array(image.convert("RGB"))
            result = self.ocr_model.ocr(image_np)
            coords += self._extract_from_ocr_result(result)
        return coords

    def _extract_from_ocr_result(self, result) -> List[Tuple[float, float]]:
        if not result or not isinstance(result[0], list):
            return []

        entries = []
        for line in result[0]:
            poly, (text, score) = line
            if score < self.min_score:
                continue
            x_center = sum(p[0] for p in poly) / len(poly)
            y_center = sum(p[1] for p in poly) / len(poly)
            entries.append((round(y_center), round(x_center), text))

        entries.sort(key=itemgetter(0, 1))
        texts = [entry[2] for entry in entries]

        texts = [
            t.strip() for t in texts
            if t.strip() not in {"A", "B", "C", "D", "E"}
            and not self._is_prefixed_number(t.strip())
        ]

        coordinates = []
        i = 0
        while i < len(texts):
            text = texts[i]
            if re.fullmatch(r"(X|Y|Longitude|Latitude|x \(m\)|Y \(m\)|Distances|Angles)", text, re.IGNORECASE):
                i += 1
                numeric_strings = []
                while i < len(texts) and self._has_number(texts[i]):
                    numeric_strings += re.findall(r"-?\d+(?:\.\d+)?", texts[i])
                    i += 1
                numbers = [float(n) for n in numeric_strings]
                coords = [(numbers[j], numbers[j+1]) for j in range(0, len(numbers)-1, 2)]
                coordinates += coords
            else:
                i += 1

        return coordinates

    @staticmethod
    def _has_number(line: str) -> bool:
        return bool(re.search(r"\d+\.\d+", line))

    @staticmethod
    def _is_prefixed_number(word: str) -> bool:
        return re.fullmatch(r"[A-Z]?\d+", word) is not None
