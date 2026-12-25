# Enterprise Knowledge Platform — Secure RAG with RBAC

## Brief One-Line Summary
A secure enterprise RAG platform that answers employee questions from company documents while enforcing role-based access control (RBAC) at the retrieval level. It runs as a FastAPI backend with a Streamlit front end.

## Overview
This project builds an enterprise question-answering system using Retrieval-Augmented Generation (RAG). Instead of relying only on the LLM's knowledge, the system retrieves relevant information from internal company documents and uses that context to generate grounded answers.

A key feature of the platform is retrieval-level Role-Based Access Control (RBAC). Each user is assigned a role, and the system maps that role to the departments they are allowed to access. Documents are tagged with department metadata during ingestion, and unauthorized documents are filtered out during retrieval — before any context is sent to the LLM.

The application is split into a FastAPI backend, which handles login, sessions, access control and retrieval, and an interactive Streamlit front end. It includes authentication, source citations, and audit logging.

## Demo

**Live Demo:** [Try it here →](https://enterprise-knowledge-platform-o5bl.onrender.com)

The demo runs on Render's free tier, so the first load can take about a minute while the service wakes up.

**Demo Accounts**

| Username | Password | Role | Allowed Departments |
|---|---|---|---|
| engineer | engineer123 | Engineer | Engineering, General |
| hr | hr123 | HR | HR, General |
| manager | manager123 | Manager | Engineering, HR, General |

**Login Screen**
![Login Screen](screenshots/login.png)

**RAG Question Answering**
![RAG Question Answering](screenshots/rag_chat.png)

**Role-Based Access Control**
![RBAC Access Control](screenshots/rbac.png)

## Problem Statement
Traditional enterprise chatbots can expose sensitive information if access control is implemented only at the application or response level.

For example, an Engineer should be able to access Engineering documents but should not be able to retrieve HR documents.

This project addresses the problem by enforcing access permissions during the retrieval stage itself. Only document chunks belonging to departments permitted for the logged-in user's role are retrieved and passed to the LLM.

## Data Sources
The system uses a set of sample enterprise documents organized by department:

- **Engineering** — Deployment SOP, Incident Response SOP, Security Policy
- **HR** — Compensation Policy, Leave Policy
- **General** — Company Handbook

The documents are synthetic samples written for this project, about two pages each (29 chunks at the current chunk size).

Supported document formats:
- PDF
- DOCX
- TXT

## Tools and Technologies
- **Language:** Python
- **Frameworks:** LangChain, FastAPI, Streamlit
- **API Server:** Uvicorn
- **Vector Store:** ChromaDB
- **Embeddings:** OpenAI text-embedding-3-small
- **LLM:** OpenAI gpt-4o-mini
- **Authentication:** SQLite, bcrypt, server-side sessions
- **Evaluation:** Recall@K, Access-Control Accuracy, LLM-based Faithfulness
- **Deployment:** Render
- **Development:** VS Code

## Project Structure
```
enterprise-knowledge-platform/
│
├── backend/
│   └── api.py              # FastAPI backend: login, sessions, access control, /ask
│
├── frontend/
│   └── app.py              # Streamlit user interface (calls the API)
│
├── auth.py                 # Authentication and role-permission mapping
├── rag.py                  # Document ingestion, retrieval, generation and audit logging
├── evaluation.py           # Offline evaluation pipeline and metrics
├── requirements.txt        # Python dependencies
├── start.sh                # Starts the API and the Streamlit app (used on Render)
├── test_questions.csv      # 77 evaluation questions and expected results
│
├── company_docs/
│   ├── Engineering/
│   │   ├── Deployment_SOP.pdf
│   │   ├── Incident_Response_SOP.pdf
│   │   └── Security_Policy.docx
│   │
│   ├── HR/
│   │   ├── HR_Compensation_Policy.pdf
│   │   └── HR_Leave_Policy.pdf
│   │
│   └── General/
│       └── Company_Handbook.pdf
│
├── screenshots/
│   ├── login.png
│   ├── rag-chat.png
│   └── rbac.png
│
├── .gitignore
└── README.md
```

## Methods

### 1. Document Ingestion
The ingestion pipeline loads PDF, DOCX and TXT documents using LangChain document loaders.

Documents are split into smaller chunks using `RecursiveCharacterTextSplitter`.

Each chunk is assigned metadata including:
- `department`
- `source`
- `document_id`
- `chunk_index`

This metadata is later used for document filtering and source identification.

### 2. Embedding & Vector Storage
Each document chunk is converted into an embedding using OpenAI's `text-embedding-3-small` model.

The embeddings are stored persistently in ChromaDB.

The vector store allows the system to retrieve document chunks based on semantic similarity to the user's question.

### 3. Role-Based Access Control
Users are authenticated using SQLite and bcrypt.

Each role is mapped to a set of allowed departments:

| Role | Allowed Departments |
|---|---|
| Engineer | Engineering, General |
| HR | HR, General |
| Manager | Engineering, HR, General |

This permission mapping is applied during retrieval, not after — the department filter is passed directly into the vector search itself, so restricted content is excluded from the results before it ever reaches the LLM.

After login, the API issues a random session ID and keeps the user's role on the server. The browser sends only that session ID, and the allowed departments are looked up from the role on every request, so a client cannot choose its own access.

### 4. Secure Retrieval
When a user asks a question, the FastAPI `/ask` endpoint first identifies the user's role from the session and looks up the allowed departments on the server.

The user's question is then used to perform semantic search in ChromaDB with the department permission filter applied.

Only authorized document chunks are returned.

```
User Question
      ↓
User Role
      ↓
Allowed Departments
      ↓
Semantic Search + Department Filter
      ↓
Authorized Document Chunks
```

### 5. Answer Generation
The retrieved document chunks are passed as context to OpenAI gpt-4o-mini.

The LLM is instructed to answer only using the retrieved context and not invent information.

The response also includes the source document names used to generate the answer.

```
Authorized Document Chunks
            ↓
       GPT-4o-mini
            ↓
     Grounded Answer
            ↓
      Source Documents
```

### 6. Source Citations
The application displays the source documents used for the generated answer.

For example:

```
Answer:
The deployment procedure requires ...

Sources:
- Deployment_SOP.pdf
```

This helps users understand where the answer was obtained from.

### 7. Audit Logging
User queries and retrieval information are recorded in an SQLite audit database.

The audit log stores information such as:
- Timestamp
- Username
- Role
- User question
- Allowed departments
- Retrieved sources
- Number of retrieved chunks

This provides traceability for user activity and document retrieval.

### 8. Evaluation
The project includes an offline evaluation pipeline using `test_questions.csv`, which contains 77 questions (44 findable, 23 blocked and 10 no_answer).

The test cases cover three scenarios:
- **findable** — the expected document should be retrieved
- **blocked** — the document exists but should not be accessible to the user's role
- **no_answer** — no document contains the required information

The evaluation uses the same retrieval and answer-generation pipeline as the application.

## Architecture

### Document Ingestion Pipeline
```
Company Documents
       ↓
Document Loaders
       ↓
Text Splitting
       ↓
Metadata Creation
       ↓
OpenAI Embeddings
       ↓
ChromaDB
```

### Query Pipeline
```
User Login
     ↓
Authentication
     ↓
Session ID
     ↓
User Role
     ↓
Permission Mapping
     ↓
User Question
     ↓
Query Embedding
     ↓
RBAC Filter
     ↓
ChromaDB Retrieval
     ↓
Authorized Context
     ↓
GPT-4o-mini
     ↓
Answer + Sources
     ↓
Audit Logging
```

### Backend API
```
Streamlit front end (frontend/app.py)
        ↓  HTTP request + session ID
FastAPI backend (backend/api.py)
        ↓
retrieve() with department filter → answer_question() → log_query()
```

| Endpoint | Purpose |
|---|---|
| `POST /login` | Checks the password and returns a session ID, role and allowed departments |
| `POST /ask` | Takes a question and returns the answer and sources, using the role from the server session |
| `POST /logout` | Ends the session immediately |
| `GET /health` | Simple status check |

When the API is running locally, interactive API documentation is available at `/docs`.

## Key Insights
- RBAC is enforced at the retrieval level rather than only at the application or response level.
- Unauthorized document chunks are filtered before reaching the LLM.
- Department metadata is used to enforce document-level access based on user roles.
- The same RAG pipeline is used for both the application and evaluation.
- Source documents are displayed with generated answers.
- If no authorized information is retrieved, the system does not make an unnecessary LLM call.
- Authentication and audit logging provide additional security and traceability.
- Access rules run on the server: the browser sends only a session ID, and the allowed departments are looked up from the user's role on every request.
- The interface and the backend are separate, so the same API could serve a different front end.

## App / Output
The application is built using Streamlit and provides an interactive interface for employees.

**Login**
Users log in using their username and password. Logging out ends the server-side session immediately.

**Role Information**
After login, the application displays the user's role and allowed departments.

**Question Answering**
Users can enter questions related to company documents and receive answers based on the documents they are authorized to access.

**Authorized Access Example**
```
Role: Engineer

Question:
"What are the deployment procedures?"

Result:
Engineering document retrieved

Answer:
Generated using the authorized document context

Source:
Deployment_SOP.pdf
```

**Restricted Access Example**
```
Role: Engineer

Question:
"What is the company leave policy?"

Result:
HR document is restricted

HR_Leave_Policy.pdf
        ↓
Not retrieved
        ↓
Not passed to the LLM
```

**Manager Access Example**
```
Role: Manager

Question:
"What is the company leave policy?"

Result:
HR document is allowed

HR_Leave_Policy.pdf
        ↓
Retrieved
        ↓
Passed to the LLM
        ↓
Answer + Source
```

## Evaluation Metrics

**Recall@K**
Measures whether the expected document is present among the top K retrieved documents.

The current system uses K = 5, so Recall@K represents Recall@5.

**Access-Control Accuracy**
Measures whether restricted documents are correctly prevented from being retrieved.

For blocked test cases, the expected restricted document should not appear in the retrieved sources.

**Faithfulness**
Measures whether the generated answer is supported by the retrieved document context.

An LLM-based judge is used to evaluate the faithfulness of the generated answers.

## How to Run this Project?

**1. Clone the Repository**
```
git clone <your-github-repository-url>
cd "Enterprise Knowledge Platform"
```

**2. Create a Virtual Environment**
```
python -m venv myvenv
```

**3. Activate the Virtual Environment**

For Windows:
```
myvenv\Scripts\activate
```

**4. Install Dependencies**
```
pip install -r requirements.txt
```

**5. Configure OpenAI API Key**

Create a `.env` file in the project directory:
```
OPENAI_API_KEY=your_api_key
```

**6. Add Documents**

Place the company documents inside:
```
company_docs/
├── Engineering/
├── HR/
└── General/
```

**7. Build the Vector Store and Create the Demo Users**

Run:
```
python rag.py
python -c "from auth import setup_database; setup_database(create_demo_users=True)"
```
The first command loads the documents, splits them into chunks, generates embeddings, and stores them in ChromaDB. The second creates the demo accounts listed above.

**8. Run the Application**

Start the FastAPI backend (Terminal 1):
```
uvicorn backend.api:app --port 8000
```

Start the Streamlit front end (Terminal 2):
```
streamlit run frontend/app.py
```
The application will open in the browser. If the API runs on a different address, set the `API_URL` environment variable.

**9. Run Evaluation**

To evaluate the system:
```
python evaluation.py
```
The evaluation uses `test_questions.csv` (77 questions) and calculates Recall@K, Access-Control Accuracy, and Faithfulness.

**Deployment (Render)**

The live demo runs on Render using `bash start.sh`. The script builds the vector store, creates the demo users, starts the API on a private port, and starts Streamlit on the public port. On Render's free tier the disk is not persistent, so the index and users are rebuilt on every start. Sessions are kept in memory, so everyone is signed out after a restart.

## Results & Conclusion
The project demonstrates an end-to-end enterprise RAG system with secure document retrieval.

The complete workflow combines:
```
Document Ingestion
       ↓
Text Chunking
       ↓
Embeddings
       ↓
ChromaDB
       ↓
Authentication
       ↓
RBAC
       ↓
Permission-Filtered Retrieval
       ↓
LLM Answer Generation
       ↓
Source Citations
       ↓
Audit Logging
       ↓
Evaluation
```

The main security feature is retrieval-level RBAC. Unauthorized documents are filtered during retrieval and therefore are not included in the context provided to the LLM.

The system is evaluated using Recall@K, Access-Control Accuracy, and LLM-based Faithfulness.

**Evaluation results (77 questions, K = 5)**

| Metric | Score |
|---|---|
| Recall@5 | 1.00 |
| Access-Control Accuracy | 1.00 |
| Faithfulness | 1.00 |

These scores come from a small set of synthetic documents, so they show that the pipeline and the access rules work as designed, not how the system would perform at enterprise scale. Faithfulness is judged by an LLM that is the same model used to generate the answers.

## Future Work
- Add document-level and user-level permissions.
- Support more enterprise document formats.
- Add document upload and automatic indexing.
- Implement hybrid keyword and vector search.
- Evaluate on larger, real-world document collections.
- Add monitoring and analytics dashboards.
- Add document versioning and more granular permission management.
- Store sessions in a database so they survive restarts.
- Use a persistent disk for the vector store and user database on deployment.