from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import User, VideoProject, get_db
from auth import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])

class ProjectRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    game: str = Field(min_length=1, max_length=100)

@router.post("/")
def create_project(
    data: ProjectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = VideoProject(
        user_id=current_user.id,
        title=data.title.strip(),
        game=data.game.strip(),
        status="created"
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return {
        "message": "Project created",
        "project": {
            "id": project.id,
            "title": project.title,
            "game": project.game,
            "status": project.status
        }
    }

@router.get("/")
def project_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    projects = (
        db.query(VideoProject)
        .filter(VideoProject.user_id == current_user.id)
        .order_by(VideoProject.created_at.desc())
        .all()
    )

    return {
        "total": len(projects),
        "projects": [
            {
                "id": project.id,
                "title": project.title,
                "game": project.game,
                "status": project.status,
                "created_at": project.created_at.isoformat()
            }
            for project in projects
        ]
    }
  
