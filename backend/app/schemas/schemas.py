from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth & User ----------
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: Literal["student", "teacher"] = "student"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    role: str
    avatar_url: Optional[str] = None
    interface_lang: str = "kk"
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    new_password: Optional[str] = Field(None, min_length=8, max_length=128)
    interface_lang: Optional[Literal["kk", "ru", "en"]] = None


class ProfileStats(BaseModel):
    tests_created: int
    materials_uploaded: int
    tests_taken: int
    average_percent: float


class ProfileResponse(BaseModel):
    user: UserOut
    stats: ProfileStats


# ---------- Materials ----------
class MaterialOut(BaseModel):
    material_id: int
    file_name: str
    file_type: str
    file_size: int
    uploaded_at: datetime
    text_preview: Optional[str] = None

    class Config:
        from_attributes = True


class MaterialDetail(MaterialOut):
    extracted_text: str


# ---------- Answers & Questions ----------
class AnswerBase(BaseModel):
    answer_text: str = Field(..., min_length=1)
    is_correct: bool = False


class AnswerOut(AnswerBase):
    answer_id: int

    class Config:
        from_attributes = True


class AnswerForStudent(BaseModel):
    answer_id: int
    answer_text: str

    class Config:
        from_attributes = True


class QuestionBase(BaseModel):
    question_id: Optional[int] = None   # бар сұрақты орнында жаңарту үшін (нәтиже тарихы жоғалмайды)
    question_text: str = Field(..., min_length=1)
    question_type: Literal["single", "multiple", "true_false", "open"] = "single"
    order_no: int = 1
    points: int = 1
    source_fragment: Optional[str] = ""
    source_page: Optional[str] = ""
    topic: Optional[str] = ""
    bloom_level: Optional[str] = ""
    key_terms: Optional[str] = ""
    explanation: Optional[str] = ""
    answers: List[AnswerBase] = []


class QuestionOut(BaseModel):
    question_id: int
    test_id: int
    question_text: str
    question_type: str
    order_no: int
    points: int
    source_fragment: Optional[str] = ""
    source_page: Optional[str] = ""
    topic: Optional[str] = ""
    bloom_level: Optional[str] = ""
    key_terms: Optional[str] = ""
    explanation: Optional[str] = ""
    answers: List[AnswerOut] = []

    class Config:
        from_attributes = True


class QuestionForStudent(BaseModel):
    question_id: int
    question_text: str
    question_type: str
    order_no: int
    points: int
    answers: List[AnswerForStudent] = []

    class Config:
        from_attributes = True


# ---------- Tests ----------
class GenerateTestRequest(BaseModel):
    material_id: int
    title: Optional[str] = None
    topic: Optional[str] = ""
    question_count: Literal[5, 10, 15, 20, 30] = 10
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    language: Literal["kk", "ru", "en"] = "kk"
    question_types: List[Literal["single", "multiple", "true_false", "open"]] = ["single"]
    time_limit_min: int = Field(default=15, ge=1, le=180)


class GenerationJobOut(BaseModel):
    job_id: str
    status: str                     # queued / running / done / error
    stage: int                      # 1..5
    progress: int                   # 0..100
    test_id: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    warnings: List[dict] = []       # [{code, message}]


class RegenerateQuestionRequest(BaseModel):
    question_type: Literal["single", "multiple", "true_false", "open"] = "single"
    avoid_texts: List[str] = []


class TestSummary(BaseModel):
    test_id: int
    material_id: Optional[int] = None
    material_name: Optional[str] = None
    title: str
    difficulty: str
    language: str
    question_count: int
    time_limit_min: int
    created_at: datetime
    is_owner: bool = True
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    share_count: int = 0

    class Config:
        from_attributes = True


class TestDetail(TestSummary):
    topic: Optional[str] = ""
    questions: List[QuestionOut] = []


class TestForStudent(TestSummary):
    questions: List[QuestionForStudent] = []


class TestUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    difficulty: Optional[Literal["easy", "medium", "hard"]] = None
    time_limit_min: Optional[int] = Field(None, ge=1, le=180)
    questions: Optional[List[QuestionBase]] = None


class ShareCreateRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=120)


class ShareOut(BaseModel):
    share_id: int
    user_id: int
    full_name: str
    email: str
    created_at: datetime


class SharedResultOut(BaseModel):
    result_id: int
    user_id: int
    full_name: str
    email: str
    score: int
    max_score: int
    percent: float
    duration_sec: int
    finished_at: datetime


# ---------- Testing & Results ----------
class SubmittedAnswerItem(BaseModel):
    question_id: int
    selected_answer_ids: List[int] = []
    open_text: Optional[str] = None


class SubmitTestRequest(BaseModel):
    duration_sec: int = Field(..., ge=0)
    answers: List[SubmittedAnswerItem]


class QuestionResultDetail(BaseModel):
    question_id: int
    order_no: int
    question_text: str
    question_type: str
    points: int
    earned_points: int
    is_correct: bool
    user_answer_text: str
    correct_answer_text: str
    explanation: Optional[str] = ""
    source_fragment: Optional[str] = ""
    source_page: Optional[str] = ""
    topic: Optional[str] = ""
    bloom_level: Optional[str] = ""
    similarity: Optional[float] = None


class TopicStat(BaseModel):
    topic: str
    correct: int
    total: int


class TestResultSummary(BaseModel):
    result_id: int
    test_id: int
    test_title: str
    score: int
    max_score: int
    percent: float
    duration_sec: int
    finished_at: datetime

    class Config:
        from_attributes = True


class TestResultDetail(TestResultSummary):
    correct_count: int
    wrong_count: int
    ai_recommendation: str
    weak_topics: List[str] = []
    topic_stats: List[TopicStat] = []
    question_details: List[QuestionResultDetail] = []


# ---------- History & Dashboard ----------
class HistoryItemOut(BaseModel):
    history_id: int
    action: str
    details: str
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardResponse(BaseModel):
    total_tests: int
    total_materials: int
    completed_tests: int
    average_percent: float
    recent_tests: List[TestSummary]
    recent_history: List[HistoryItemOut]


class StatisticsResponse(BaseModel):
    completed_tests: int
    average_percent: float
    highest_percent: float
    results_history: List[TestResultSummary]
