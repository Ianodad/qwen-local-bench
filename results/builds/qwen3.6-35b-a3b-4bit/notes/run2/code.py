from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

app = FastAPI()

notes = []
next_id = 1

class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1)
    content: str

@app.post("/notes", status_code=201)
def create_note(note: NoteCreate):
    global next_id
    new_note = {"id": next_id, "title": note.title, "content": note.content}
    notes.append(new_note)
    next_id += 1
    return new_note

@app.get("/notes", status_code=200)
def get_notes():
    return notes

@app.get("/notes/{note_id}", status_code=200)
def get_note(note_id: int):
    for n in notes:
        if n["id"] == note_id:
            return n
    raise HTTPException(status_code=404, detail="Note not found")

@app.put("/notes/{note_id}", status_code=200)
def update_note(note_id: int, note: NoteCreate):
    for n in notes:
        if n["id"] == note_id:
            n["title"] = note.title
            n["content"] = note.content
            return n
    raise HTTPException(status_code=404, detail="Note not found")

@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    for i, n in enumerate(notes):
        if n["id"] == note_id:
            notes.pop(i)
            return Response(status_code=204)
    raise HTTPException(status_code=404, detail="Note not found")
