from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, field_validator

app = FastAPI()
notes = {}
next_id = 1

class NoteIn(BaseModel):
    title: str
    content: str
    @field_validator("title")
    @classmethod
    def not_empty(cls, v):
        if not v.strip():
            raise ValueError("title required")
        return v

@app.post("/notes", status_code=201)
def create(n: NoteIn):
    global next_id
    note = {"id": next_id, "title": n.title, "content": n.content}
    notes[next_id] = note
    next_id += 1
    return note

@app.get("/notes")
def list_notes():
    return list(notes.values())

@app.get("/notes/{nid}")
def get_note(nid: int):
    if nid not in notes:
        raise HTTPException(404)
    return notes[nid]

@app.put("/notes/{nid}")
def update(nid: int, n: NoteIn):
    if nid not in notes:
        raise HTTPException(404)
    notes[nid].update(title=n.title, content=n.content)
    return notes[nid]

@app.delete("/notes/{nid}", status_code=204)
def delete(nid: int):
    if nid not in notes:
        raise HTTPException(404)
    del notes[nid]
    return Response(status_code=204)
