"""A small in-memory notes REST API built with FastAPI.

All state lives in a single module-level dictionary, so nothing survives a
restart.  Ids are handed out by a never-decreasing counter, which means the id
of a deleted note is never reused.

Run it with:  uvicorn notes_api:app --reload
"""

from typing import Dict, List, Tuple

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI(title="Notes API", version="1.0.0")


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #
class NoteIn(BaseModel):
    """Body accepted by POST /notes and PUT /notes/{id}."""

    title: str
    content: str


class Note(BaseModel):
    """A note as returned by the API."""

    id: int
    title: str
    content: str


# --------------------------------------------------------------------------- #
# In-memory storage
# --------------------------------------------------------------------------- #
_notes: Dict[int, Note] = {}
_next_id: int = 1


def _get_note_or_404(note_id: int) -> Note:
    """Fetch a note by id or answer 404."""
    note = _notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


def _validated_fields(payload: NoteIn) -> Tuple[str, str]:
    """Return the (title, content) pair, rejecting an empty title."""
    title, content = payload.title, payload.content
    if not title.strip():
        raise HTTPException(status_code=422, detail="title must not be empty")
    return title, content


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
@app.post("/notes", response_model=Note, status_code=201)
def create_note(payload: NoteIn) -> Note:
    """Create a new note."""
    global _next_id
    title, content = _validated_fields(payload)
    note = Note(id=_next_id, title=title, content=content)
    _notes[note.id] = note
    _next_id += 1
    return note


@app.get("/notes", response_model=List[Note], status_code=200)
def list_notes() -> List[Note]:
    """Return every note, in creation order."""
    return list(_notes.values())


@app.get("/notes/{note_id}", response_model=Note, status_code=200)
def get_note(note_id: int) -> Note:
    """Return a single note."""
    return _get_note_or_404(note_id)


@app.put("/notes/{note_id}", response_model=Note, status_code=200)
def replace_note(note_id: int, payload: NoteIn) -> Note:
    """Replace the title and content of an existing note."""
    _get_note_or_404(note_id)
    title, content = _validated_fields(payload)
    note = Note(id=note_id, title=title, content=content)
    _notes[note_id] = note
    return note


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int) -> Response:
    """Delete a note and answer with an empty body."""
    _get_note_or_404(note_id)
    del _notes[note_id]
    return Response(status_code=204)


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
