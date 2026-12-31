from collections import OrderedDict
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator
from starlette.concurrency import run_in_threadpool

from .gateway import generate_answer
from .knowledge import RETAKE, answer_question, entries, study_examples
from .model import MAX_BYTES, MODEL_NAME, PROJECT, SAMPLE, InvalidImage, LeafClassifier

STATIC = Path(__file__).with_name("static")


@asynccontextmanager
async def lifespan(app):
    app.state.classifier = await run_in_threadpool(LeafClassifier)
    app.state.diagnoses = OrderedDict()
    app.state.records_lock = Lock()
    async with httpx.AsyncClient(timeout=12, follow_redirects=False, trust_env=False) as client:
        app.state.ai_client = client
        yield


app = FastAPI(title="植物叶片识别 API", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class StudyQuestion(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        text = value.strip()
        if not 1 <= len(text) <= 300:
            raise ValueError("请输入 1–300 字的问题。")
        return text


class Question(StudyQuestion):
    diagnosis_id: UUID


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/sample.jpg", include_in_schema=False)
def sample():
    return FileResponse(SAMPLE, media_type="image/jpeg")


@app.get("/api/v1/knowledge")
def knowledge_catalog():
    return [{**entry, "questions": list(study_examples(entry))} for entry in entries.values()]


@app.get("/api/v1/knowledge/{class_id}")
def knowledge_entry(class_id: int):
    if class_id not in entries:
        raise HTTPException(404, "知识库中没有这个类别。")
    return entries[class_id]


@lru_cache(maxsize=38)
def examples(class_id):
    folder = PROJECT / "data/raw/color" / knowledge_entry(class_id)["label"]
    photos = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".jpg", ".jpeg"} and p != SAMPLE)
    if folder == SAMPLE.parent:
        photos.insert(0, SAMPLE)
    return photos[:3]


@app.get("/api/v1/gallery/{class_id}/{index}")
def gallery(class_id: int, index: int):
    photos = examples(class_id)
    if not 0 <= index < len(photos):
        raise HTTPException(404, "样本不存在。")
    return FileResponse(photos[index], media_type="image/jpeg")


@app.get("/apple-gradcam.png", include_in_schema=False)
def apple_cam():
    image = next((PROJECT / "results/gradcam").glob(SAMPLE.stem + "_gradcam_*.png"), None)
    if not image:
        raise HTTPException(404, "未找到该样本的热力图。")
    return FileResponse(image)


@app.post("/api/v1/study/{class_id}")
async def study(class_id: int, request: StudyQuestion):
    entry = knowledge_entry(class_id)
    answer, status = await generate_answer(app.state.ai_client, request.question, entry, "study")
    if answer is None:
        return {"mode": "local_knowledge", "ai_status": status, **answer_question(request.question, entry, "study")}
    return {"mode": "ai", "ai_status": status, **answer}


@app.post("/api/v1/predict")
async def predict(image: UploadFile):
    try:
        data = await image.read(MAX_BYTES + 1)
    finally:
        await image.close()
    if not data:
        raise HTTPException(400, "请上传一张叶片图片。")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "图片太大，请上传 10 MB 以内的文件。")
    try:
        raw_predictions, inference_ms = await run_in_threadpool(app.state.classifier.predict, data)
    except InvalidImage as exc:
        raise HTTPException(415, str(exc)) from exc

    candidates = [
        {**{field: entries[class_id][field] for field in ("class_id", "label", "crop", "name", "healthy")},
         "score": score}
        for class_id, score in raw_predictions
    ]
    first, second, _ = candidates
    # An uncalibrated heuristic for when to ask for another photo.
    if first["score"] < 0.65 or first["score"] - second["score"] < 0.15:
        status, message = "uncertain", RETAKE
    elif first["healthy"]:
        status, message = "healthy", entries[first["class_id"]]["symptoms"]
    else:
        status, message = "candidate", "根据叶片照片给出的模型初步判断。"

    diagnosis_id = uuid4()
    with app.state.records_lock:
        records = app.state.diagnoses
        records[diagnosis_id] = (first["class_id"], status)
        if len(records) > 256:
            records.popitem(last=False)
    return {
        "diagnosis_id": diagnosis_id,
        "status": status,
        "message": message,
        "model": MODEL_NAME,
        "inference_ms": inference_ms,
        "knowledge_class_id": first["class_id"],
        "prediction": first,
        "top_predictions": candidates,
    }


@app.post("/api/v1/ask")
async def ask(request: Question):
    with app.state.records_lock:
        record = app.state.diagnoses.get(request.diagnosis_id)
    if record is None:
        raise HTTPException(404, "识别记录已失效，请重新识别图片。")
    class_id, status = record
    entry = entries[class_id]
    answer, ai_status = await generate_answer(app.state.ai_client, request.question, entry, status)
    mode = "ai"
    if answer is None:
        answer = answer_question(request.question, entry, status)
        mode = "local_knowledge"
    return {
        "diagnosis_id": request.diagnosis_id, "class_id": class_id,
        "mode": mode, "ai_status": ai_status, **answer,
    }
