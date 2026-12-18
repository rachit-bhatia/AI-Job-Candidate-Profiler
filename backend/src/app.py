import asyncio
from pathlib import Path
from tempfile import gettempdir

from fastapi import APIRouter, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from text_extraction import get_contents
from processors.process_candidate_docs import create_candidate_graph
from processors.process_job_desc import extract_skills_from_jd
from agents.matcher_agent import match_candiate_skills, print_report
from gemini_retry import (
    GeminiProcessingStatus,
    GeminiRateLimitError,
    GeminiServiceUnavailableError,
)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
api_router = APIRouter(prefix="/candidate-matcher")


@app.exception_handler(GeminiRateLimitError)
async def handle_gemini_rate_limit(_: Request, exc: GeminiRateLimitError):
    return JSONResponse(status_code=429, content={"detail": str(exc)})


@app.exception_handler(GeminiServiceUnavailableError)
async def handle_gemini_service_unavailable(
    _: Request, exc: GeminiServiceUnavailableError
):
    return JSONResponse(status_code=503, content={"detail": str(exc)})
class MatchRequest(BaseModel):
    candidate_repos: dict[str, dict[str, str]]
    cv_filepath: str
    jd_text: str


@api_router.post("/upload-cv")
async def upload_cv(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF CV")

    upload_dir = Path(gettempdir()) / "candidate-profiler"
    upload_dir.mkdir(parents=True, exist_ok=True)
    cv_path = upload_dir / f"{Path(file.filename or 'candidate').stem}.pdf"
    cv_path.write_bytes(await file.read())

    return {"cv_filepath": str(cv_path), "filename": file.filename}

@api_router.get("/github-contents")
async def get_github_contents(github_url: str):
    try:
        contents = await get_contents(github_url)
        return {"valid": True, "contents": contents}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@api_router.post("/match")
async def match_candidate(request: MatchRequest):
    processing_status = GeminiProcessingStatus()
    candidate_skill_graph = await create_candidate_graph(
        request.candidate_repos,
        request.cv_filepath,
        processing_status,
    )
    candidate_skill_nodes = [
        data
        for _, data in candidate_skill_graph.nodes(data=True)
        if data.get("type") == "Skill"
    ]
    jd_skills = await extract_skills_from_jd(request.jd_text, processing_status)

    print("Proceeding to match candidate skills against JD skills")

    #match the JD skills against the candidate skills
    match_results = await match_candiate_skills(
        jd_skills,
        candidate_skill_nodes,
        processing_status,
    )
    match_report = print_report(match_results, processing_status)

    return {"result": match_report}

app.include_router(api_router)

if __name__ == "__main__":
    print(asyncio.run(match_candidate(MatchRequest(
    candidate_repos={
        "AI-Job-Candidate-Profiler": {
            "README.md": "# AI-Job-Candidate-Profiler"
        },
        "File-Management-System": {
            "README.md": "# File Management System Web App\nThis project is a File Management System built using Vue.js, Express.js, Firebase, and AWS S3. It provides functionalities to upload, download, rename, and delete files. File metadata is stored in Firebase Firestore, while the files themselves are stored in an AWS S3 bucket.\n\n### Features\n- Upload Files: Users can upload files to the S3 bucket. Metadata is stored in Firestore.\n- Download Files: Retrieve files stored in the S3 bucket.\n- Rename Files: Update the file name in the metadata.\n- Delete Files: Remove files from both S3 and Firestore.\n- Responsive Frontend: Built using Vue.js for a seamless user experience.\n- REST API Backend: Developed using Express.js.\n\n### Pre-requisites\nTo run the project locally, you need:\n- Node.js installed on your system\n- An AWS Account with an S3 bucket\n- A Firebase Project with Firestore enabled\n\n### Getting Started\n1. Clone the repository:\n```\ngit clone https://github.com/rachit-bhatia/file-management-system.git\ncd file-management-system\n```\n\n2. Install dependencies:\n```\nnpm install\n```\n 3. Create a .env file in the root directory based on the provided .env.example\n\n 4. Fetch Firebase credentials:\n    - Go to your Firebase console and select your project\n    - Create a new collection in your project's Cloud Firestore\n    - Naivigate to your Project Settings > Service Accounts\n    - Generate a new private key and download the JSON file\n    - Fill in the required credentials in the .env file\n\n 5. Fetch AWS credentials:\n    - Go to S3 from your AWS Management Console and create a new bucket for storage\n    - Then go to IAM from your AWS Management console\n    - Naivigate to IAM > Users\n    - Create a new user (if not already created) with programmatic access and attach the policy for read and write access\n    - Generate an access key and a secret key and fill them \n    - Fill in the required credentials in the .env file\n\n6. Run the project:\n```\nnpm run dev\n```\n\n### App Samples\n<div style=\"display: flex; flex-direction: row;\">\n  <img src=\"./sample_imgs/Main%20Screen%20Sample.png\" alt=\"Main Screen Image\" style=\"width: 700px; padding: 20px;\"/>\n  <img src=\"./sample_imgs/File%20Upload%20Sample.png\" alt=\"File Upload Image\" style=\"width: 700px; padding: 20px;\"/>\n  <img src=\"./sample_imgs/File%20Delete%20Sample.png\" alt=\"File Delete Image\" style=\"width: 700px; padding: 20px;\"/>\n</div>\n\n"
        },
        "Currency-Converter-iOS": {
            "README.md": "## Currency Converter iOS App\nA Swift-based iOS application built with UIKit that allows users to convert currencies using real-time exchange rates. The app supports offline access using Core Data and follows the MVVM architecture pattern.\n\n### Features\n- Convert a specified amount from one currency to another\n- Select a base currency and view all exchange rates relative to it\n- Fetch live exchange rates using [ExchangeRatesAPI.io](https://exchangeratesapi.io)\n- Persist the most recent exchange rates for offline access using Core Data\n- MVVM architecture with a clean separation of concerns\n- Built using UIKit and Storyboard\n- API key management using `.xcconfig` (excluded from source control)\n\n### Pre-requisites\n- An [ExchangeRatesAPI.io](https://exchangeratesapi.io) account for an API key\n- Create a file named `Secrets.xcconfig` in the project's root directory and add your API key to it using the following line:\n```\nAPI_KEY = your_api_key_here\n```\n"
        },
        "Growth-Journey-App_Ascendia": {
            "README.md": "# Growth Journey App [Ascendia]\nA SwiftUI-based iOS app designed for iPad/Mac, that features the concept of providing hands-on learning and personal growth to users through a series of engaging challenges along a journey of different forest environments. \n\n### Features\n- Three interactive forest scenes, each building from the previous\n- A common challenge of building a ladder with different settings in each forest scene to enforce the lessons\n- Lessons on building strong foundations, managing time wisely, and learning from past mistakes woven into the gameplay\n\n### Technical Accomplishments\n- Responsive UI Scaling: The app scales views, text, and images based on the screen size, using a base scaling factor from a 14-inch MacBook Pro\n- Navigation System: Built with NavigationStack and customizable back buttons for a seamless user experience\n- State Management: Uses @State, @Binding, @EnvironmentObject, and a dedicated view model for better reusability and data flow\n- Reusable Components: Abstracted logic into a shared view model to ensure modularity and a clean architecture\n\n### Technologies Used\n- SwiftUI – For UI development\n- Grand Central Dispatch (GCD) – For background task scheduling\n- SpriteKit – For the drag-and-drop mechanism required for the ladder-building challenges\n- MVVM Architecture – Implemented separation of concerns for reusability of the logic in forest scenes\n\n### Running the project\n- Either open the .swiftpm file in Xcode on MacOS and select the simulator as Mac Catalyst or an iPad model, or run the file in Swift Playgrounds on iPadOS/MacOS\n- If you need the resolution to adapt to a new base size, update baseWidth and baseHeight in [SharedResources.swift](Ascendia.swiftpm/SharedResources.swift) to modify the viewScaleFactor. Also make sure to set new min/max widths and heights for all individual views.\n\n### App Samples\n<div style=\"display: flex; flex-direction: row;\">\n  <img src=\"AppScreenshots/TitlePageView.PNG\" alt=\"Title Page Image\" style=\"width: 400px; padding: 20px;\"/>\n  <img src=\"AppScreenshots/ForestSelectionView.PNG\" alt=\"Forest Selection Image\" style=\"width: 400px; padding: 20px;\"/>\n</div>\n<div style=\"display: flex; flex-direction: row;\">\n  <img src=\"AppScreenshots/BasicsForestView.PNG\" alt=\"Forest of Basics Image\" style=\"width: 400px; padding: 20px;\"/>\n  <img src=\"AppScreenshots/TimeForestView.PNG\" alt=\"Forest of Time Image\" style=\"width: 400px; padding: 20px;\"/>\n</div>\n"
        },
        "Mind-Mapper-Game": {
            "README.md": "# Mind-Mapper-Game\nAn iOS Swift Playgrounds app that features the detection of hand actions performed by the user, in the fashion of a twisted memory game where users memorize a set of hand poses and perform them. \n\n### Features\n- In each level, users are given a set of numbers that they need to memorize and show using their hand \n- The difficulty gets harder as the levels progress since the users need to memorize a jumbled set of emojis to show the correct hand poses \n\n### Technologies Used\n- SwiftUI and UIKit have been used to make the UI of the entire application\n- A live camera feed has been set up using AVFoundation to capture user inputs\n- Utilised the [Vision framework's](https://developer.apple.com/documentation/vision/) VNDetectHumanHandPoseRequest and VNRecognizedPoint for hand pose detection. Implemented logic to verify the difference between finger points to a set threshold, in order to recognize hand poses.\n\n### Running the project\nOpen the .swiftpm file in Xcode on MacOS and select the target simulator as an iPhone model\n\n## App Samples:\n<div style={{display: \"flex\", flexDirection: \"row\"}}>\n<img src=\"https://github.com/rachit-bhatia/Mind-Mapper-Game/blob/main/SS_imgs/howToPlay.jpg\" width=\"200\" height=\"300\"/> \n<img src=\"https://github.com/rachit-bhatia/Mind-Mapper-Game/blob/main/SS_imgs/level1.jpg\" width=\"200\" height=\"300\"/> \n<img src=\"https://github.com/rachit-bhatia/Mind-Mapper-Game/blob/main/SS_imgs/level2.jpg\" width=\"200\" height=\"300\"/> \n</div>\n"
        },
        "Hand-Exercise-Game_Plarthio": {
            "README.md": "# Hand Exercise Game App [Plarthio]\nAn iOS/iPadOS Swift Playgrounds app that gamifies hand exercises meant to alleviate discomfort due to hand arthritis. The app consists of 2 different minigames, both of which function based on a particular set of hand poses.\n\n### Features\n- 2 minigames: Each has actions that execute when a particular hand pose is made\n- The hand movements created by shifting between the hand poses serve as joint-loosening exercises\n\n\n### Technologies Used\n- SwiftUI has been used to make the UI of the entire application\n- A live camera feed has been set up using AVFoundation to capture user inputs\n- SpriteKit's game engine powers the game logic\n- Core ML hand pose classifier models were trained using Create ML and incorporated into the app to detect the hand poses. The models have been trained to detect 4 different hand poses. Since Create ML only accepts a maximum of 4000 images for the hand pose classifier, the quantity of the training datasets had to be limited. To reduce the training data within the limit without compromising model accuracy, 2 different models were trained with each model limited to 2 hand poses.\n\n### Running the project\nEither open the .swiftpm file in Xcode on MacOS and select the simulator as Mac Catalyst or an iPad model, or run the file in Swift Playgrounds on iPadOS/MacOS\n\n## Games within the app:\n### 1. Color Catch - Catch the coloured coin into the correct palette hole\n<img src=\"https://github.com/rachit-bhatia/Hand-Exercise-Game_Plarthio/blob/main/SS_imgs/Color%20Catch.jpg\" width=\"300\" height=\"400\"/> \n\n### 2. Dodge Obs - Dodge all the obstacles in the way and keep the mover running\n<img src=\"https://github.com/rachit-bhatia/Hand-Exercise-Game_Plarthio/blob/main/SS_imgs/Dodge%20Obs.jpg\" width=\"300\" height=\"400\"/> \n"
        },
    },
    cv_filepath="/Users/rachit/Documents/Resumé/Machine Learning/CV 1/PandAI-AI_Engineer/RachitBhatia_CV.pdf",
    jd_text="""
    Role Overview
    You'll build the web apps and internal tools behind Avinity Analytics' data products, with AI in the loop at every step. That covers two kinds of work. You'll use AI coding agents to ship faster, and you'll build LLM features into the products themselves. You'll own features from the database schema to the screen. You'll review and test the code AI writes as closely as your own.
    Responsibilities
    Build and maintain full-stack web apps in TypeScript, React and Next.js, from database design to UI
    Use AI coding agents (Claude Code, Cursor or similar) every day to plan, write, test and refactor code, and review every change before it ships
    Build LLM features into our products, such as Q&A over client data, report and document summaries, structured data extraction, and AI-assisted research
    Write the prompts, tool definitions and structured outputs behind those features, and test them against real examples so the answers stay accurate
    Integrate model APIs (Anthropic, OpenAI, Google, or gateways like OpenRouter) and manage cost, speed, rate limits and failures
    Design PostgreSQL schemas and queries, and keep data access secure with proper authentication, permissions and input validation
    Handle client data with care: keep API keys out of code, and keep sensitive data out of prompts and logs
    Write automated tests, debug issues anywhere in the stack, and deploy to the cloud
    Try new models and tools on real tasks and share with the team what works and what doesn't
    Qualifications
    Degree or diploma in Computer Science, Software Engineering or a related field, or equivalent experience shown through projects
    Proficient in JavaScript/TypeScript, HTML and CSS
    Experience with React (Next.js a plus) and at least one backend: Node.js, PHP/Laravel or Python
    Good SQL and relational database design (PostgreSQL or MySQL)
    Experience with REST APIs and authentication
    Comfortable with Git and pull request workflows
    Use AI coding tools regularly, and can tell when their output is wrong
    Have built at least one project (work, study or personal) that calls an LLM API
    Clear written English, since you'll write prompts, PR descriptions and notes for non-technical colleagues
    Strong problem-solving and debugging skills

    Bonus Qualifications
    Retrieval-augmented generation (RAG): embeddings, vector search (e.g. pgvector) and retrieval
    Agents and tool calling, or building MCP servers
    Testing LLM output with test sets, LLM-as-judge, or comparing models
    Charts and dashboards in the browser, or embedding Power BI or Tableau
    Cloud (AWS, GCP) and Docker
    """
))))