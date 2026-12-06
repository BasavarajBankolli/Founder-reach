from pydantic import BaseModel, Field, field_validator

Short = Field(default_factory=list, max_length=30)


def _clean(items: list[str]) -> list[str]:
    seen, out = set(), []
    for i in items:
        i = " ".join(str(i).split())[:200]
        if i and i.lower() not in seen:
            seen.add(i.lower()); out.append(i)
    return out


class ProfileData(BaseModel):
    name: str = Field(default="", max_length=120)
    education: list[str] = Short
    skills: list[str] = Short
    languages: list[str] = Short          # programming languages
    experience: list[str] = Short
    projects: list[str] = Short
    interests: list[str] = Short
    industries: list[str] = Short         # preferred industries
    locations: list[str] = Short          # preferred locations
    desired_roles: list[str] = Short
    career_goals: str = Field(default="", max_length=600)

    @field_validator("education", "skills", "languages", "experience", "projects", "interests",
                     "industries", "locations", "desired_roles", mode="before")
    @classmethod
    def clean(cls, v):
        return _clean(v) if isinstance(v, list) else []


class ParsedResume(BaseModel):
    profile: ProfileData
    method: str            # ollama | groq | regex
    needs_review: bool = True   # always true: the user must approve
