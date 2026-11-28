Yes. The prototype should have two separate interfaces: an Admin Dashboard and a Student Voice Assistant. Both communicate with the same FastAPI backend.

The admin manages university information; the student accesses that information through voice.

### 1\. Admin interface

University administrator

![Administration Module for Higher Education](https://images.openai.com/static-rsc-4/6Q__71TfdlM5iNWLm7bvhaomyzSGosHKkKZI3vF74KEaCNbSkrO97VcjzbXcYxmZvKADomlYrT-HLiJJtOHoYKptcZjn6PC7lKKinBT54ZiyHxNuhu4VlD6Je_ZC2TuJaTVCq5lvm2cD9dIUzHWR7n_IAy1sxAIBtRZ-ts6yF9IHRbWHtNDWFcyXNkjVgvH4?purpose=fullsize)

The admin dashboard should include:

* Dashboard: Overview of uploaded documents.

* Upload documents: Upload exam schedules, academic calendars, announcements and guidelines.

* Manage documents: View, replace and delete outdated documents.

* Document status: Show whether a document has been processed and indexed successfully.

Example:

| Document               | Type       | Status |
| ---------------------- | ---------- | ------ |
| Exam Schedule.pdf      | Exams      |        |
| Academic Calendar.pdf  | Calendar   |        |
| Registration Guide.pdf | Guidelines |        |

When an admin uploads a document:

PDF → FastAPI → Extract → Chunk → Embed → Supabase

The student assistant can then retrieve information from it.

### 2\. Student interface

Accessible student experience

![Teal AI voice assistant popup UI mockup showing microphone button and welcome prompt](https://images.openai.com/static-rsc-4/wNqlJKgcF_iMlDc-Xm3m5u7UVpKO8YVsIrdYhBwdeg_4Jlb3s4LyHUA6Uff3qp5iQf91jOxz_4qwx7jsePq3uitpCd51icL3iMv90QinTWR6zSwQQMxg6EmyBgg9LrGZETI2fuvCTj0C2FqSI9VKnpn53pOpUM-jk_SQUl7rhCGF1FcZ9Jd3GF6Qaw1cBFyO?purpose=fullsize)

Keep this interface extremely simple.

The student should have:

* A large microphone button.

* A language selection option (Amharic / English).

* Spoken answers.

* A way to repeat an answer.

* A way to stop audio.

* Continuous follow-up questions.

Example conversation:

Student: "When is my mathematics exam?"

Assistant: "Your mathematics exam is scheduled for Wednesday at 9 AM."

Student: "Where will it take place?"

Assistant: "It will take place in Room 204."

The student doesn't need to navigate through documents.

### 3\. How both interfaces connect

Admin

Uploads and manages documents

Student

Asks questions and hears answers

Python FastAPI backend

Handles both interfaces and all application logic

RAG pipeline

Extraction · Chunking · Embeddings · Retrieval

Supabase

Documents · Chunks · Vectors · Metadata

Addis AI

Speech recognition · Answer generation · Speech output

### 4\. Suggested project structure

university-assistant/
│
├── frontend/
│   └── src/
│       ├── admin/
│       │   ├── Dashboard.jsx
│       │   ├── UploadDocuments.jsx
│       │   └── ManageDocuments.jsx
│       │
│       └── student/
│           ├── VoiceAssistant.jsx
│           └── Conversation.jsx
│
└── backend/
    ├── main.py
    ├── config.py
    ├── routes/
    │   ├── admin.py
    │   ├── documents.py
    │   └── assistant.py
    ├── rag/
    │   ├── extract.py
    │   ├── chunk.py
    │   ├── embeddings.py
    │   └── retrieval.py
    └── services/
        ├── addis_ai.py
        └── supabase.py
### 5\. How I'd divide the two-hour build

| Time        | Deliverable                             |
| ----------- | --------------------------------------- |
| 0–15 min    | Backend, API key and Supabase setup     |
| 15–40 min   | Admin upload interface + PDF processing |
| 40–65 min   | Embeddings + Supabase vector search     |
| 65–85 min   | Student question-answering interface    |
| 85–105 min  | Voice input and spoken output           |
| 105–120 min | Test both interfaces together           |

Important: Build the admin upload and RAG pipeline first. The student interface depends on the documents being indexed.

My recommendation is to have two routes:

* /admin — university administrator dashboard.

* /assistant — accessible student voice assistant.
