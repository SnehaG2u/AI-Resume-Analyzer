import os
import time
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field

load_dotenv()
my_api_key=os.getenv("Groq_API_KEY")
if not my_api_key:
    raise ValueError("API key not found")
client= Groq(api_key= my_api_key)
model= "openai/gpt-oss-120b"
#input
job_description="""
Description
Do you want to solve real customer problems through innovative technology? Do you enjoy working on scalable services in a collaborative team environment? Do you want to see your code directly impact millions of customers worldwide?

At Amazon, we hire the best minds in technology to innovate and build on behalf of our customers. Customer obsession is part of our company DNA, which has made us one of the world's most beloved brands.

Our Software Development Engineers (SDEs) use modern technology to solve complex problems while seeing their work's impact first-hand. The challenges SDEs solve at Amazon are meaningful and influence millions of customers, sellers, and products globally. We seek individuals passionate about creating new products, features, and services while managing ambiguity in an environment where development cycles are measured in weeks, not years.

At Amazon, we believe in ownership at every level. As an SDE-I, you'll own the entire lifecycle of your code - from design through deployment and ongoing operations. This ownership mindset, combined with our commitment to operational excellence, ensures we deliver the highest quality solutions for our customers.

We're looking for curious minds who think big and want to define tomorrow's technology. At Amazon, you'll grow into the high-impact engineer you know you can be, supported by a culture of learning and mentorship. Every day brings exciting new challenges and opportunities for personal growth.
Key job responsibilities
• Collaborate and communicate effectively with experienced cross-disciplinary Amazonians to design, build, and operate innovative products and services that delight our customers, while participating in technical discussions to drive solutions forward.
• Design and develop scalable solutions using cloud-native architectures and microservices in a large distributed computing environment.
• Participate in code reviews and contribute to technical documentation.
• Build and maintain resilient distributed systems that are scalable, fault-tolerant, and cost-effective.
• Leverage and contribute to the development of GenAI and AI-powered tools to enhance development productivity while staying current with emerging technologies.
• Write clean, maintainable code following best practices and design patterns.
• Work in an agile environment practicing CI/CD principles while participating in operational responsibilities including on-call duties.
• Demonstrate operational excellence through monitoring, troubleshooting, and resolving production issues.
Basic Qualifications
- Experience with at least one general-purpose programming language such as Java, Python, C++, C#, Go, Rust, or TypeScript
- Experience with data structure implementation, basic algorithm development, and/or object-oriented design principles
- Currently has, or is in the process of obtaining a bachelor’s degree in Computer Science, Computer Engineering, Data Science, Information Systems, or related STEM fields
- Must be 18 years of age of older
Preferred Qualifications
- Experience from previous technical internship(s) or demonstrated project experience
- Experience with one or more of the following: AI tools for development productivity, Cloud platforms (preferably AWS), Database systems (SQL and NoSQL), Contributing to open-source projects, Version control systems, Debugging and troubleshooting complex systems
- Demonstrated ability to learn and adapt to new technologies quickly
- Basic understanding of software development lifecycle (SDLC)
- Strong problem-solving and analytical skills
- Excellent written and verbal communication skills
"""
#us input ko ek structured form mai convert kiya
class JobD(BaseModel):
    role:str
    required_skills:list[str]
    preferred_skills:list[str]
    minimum_experience:float | None
    educational_requirements: list[str]
    responsibilities: list[str]

jobd_schema = JobD.model_json_schema()

#how ai should behave

system_prompt = f"""
You are an expert HR assistant.
Your job is to analyze job descriptions and extract structured information from them.
Return ONLY valid JSON matching this schema:
{jobd_schema}
IMPORTANT:
Do NOT return the schema itself.
Do NOT return fields like "properties" , "title" or "type".
Fill the schema with actual information extracted from job description.

If minimum experience is not mentioned , return null.
If information for a list is missing , return an empty list.
Do not invent information.
"""
#gives ai the actual task
user_prompt= f"""
Analyze the job description:
{job_description}
"""
message_system={
    "role": "system",
    "content": system_prompt

}
message_user ={
    "role": "user" , 
    "content": user_prompt
}
response_format = {
    "type": "json_object"
}
messages= [message_system , message_user]
#making the actual api call.Applications communicated with Groq
response=client.chat.completions.create(model=model, messages=messages , response_format = response_format)
answer=response.choices[0].message.content
raw_json= answer #storing returned json text in another variable
import json   #llm returns json as text
job_data=json.loads(raw_json)
job = JobD(**job_data) # ** it unpacks the dictionary into keyword arguments
print(job.minimum_experience) #accessing individual attributes of object which is JobD using Pydantic
print(job.educational_requirements)
#done so far= converted long job descrip into structured python data using llm
#parse resume
class MatchResult(BaseModel):
    score: float = Field(ge=0, le=100)
    details: dict
class Experience(BaseModel):
    company: str | None=None #means if not present dont return error
    role: str |None=None
    duration: str |None=None
    description:str | None=None
    skills_used: list[str]=Field(default_factory=list)

class Resume(BaseModel):
     name: str | None = None
     email: str | None = None
     phone: str | None = None

     total_experience_years: float | None = None
     skills: list[str] = Field(default_factory=list)

    
     experiences: list[Experience] = Field(default_factory=list)

     education: list[str] = Field(default_factory=list)

     projects: list[str] = Field(default_factory=list)

     certifications: list[str] = Field(default_factory=list)
  

resume_schema = Resume.model_json_schema()
def final_score(job,resume):  #compare a job description with a candidate resume and calculate match score.Both argumen are objects
    match_schema = MatchResult.model_json_schema() #Generates the expected output structure for comparison
    #instruct kara ai ko kaise behave krna hai
    #model_dump_josn = converts pydantic model into json text
    #indent=2 makes the json easier to read
    prompt = f"""  
    You are an HR recruiter.
    Compare the candidate's resume with the ob description.
    JOB DESCRIPTION:
    {job.model_dump_json(indent=2)}  
    CANDIDATE RESUME:
    {resume.model_dump_json(indent=2)}
    Return JSON matching this schema:
    {match_schema}
    Give me:
    1.Candidate name
    2.Matching skills
    3.Missing important skills.
    4.Whether experience requirement is met.
    5.Overall match percentage is met
    6.A short final verdict.
    SCORING RULES:

    1. Required skills: 40 points.
    2. Preferred skills: 15 points.
    3. Relevant experience: 20 points.
    4. Education: 10 points.
    5. Relevant projects: 15 points.

    Total: 100 points.

    Only award points for evidence found in the resume.
    Do not assume a skill based on a job title.
    Explain the reason for the score. 

    Keep the response consice and easy to read.

    """
    #you create a message containing the prompt and put it in a list
    message={
        "role" : "user" , 
        "content" : prompt
    }
    messages=[message]
    response_format= {
        "type" : "json_object"
    }
    response= client.chat.completions.create(model=model , messages=messages , response_format = response_format)
    data = json.loads(response.choices[0].message.content)  #extract the response text and converts it into python dict
    return MatchResult(**data)  #pydantic validates output and create match result object

#read resume
def parse_resume(resume_text):
    system_prompt = f"""
    You are an expert resume parser.
    Extract information from the resume based on its meaning, not only based on exact section headings.
    Different resumes may use different headings.
    For example:
    -Experience
    -Professional Experience
    -Work History
    -Employemnt
    -Internships

    These may all contain relevant experience.
    Skills may also appear in the skill section , work experience , internships or projects.
    Return ONLY valid JSON matching this schema:
    {resume_schema}
     Important Rules:
     1. Do not invent information.
     2. If a list has no information , return an empty list.
     3. Include internships inside experiences.
     4. Extract skills mentioned across the entire resume.
     
"""
    user_prompt =  f"""
    Parse the following resume:
    {resume_text}
    """
    message_system={

    "role" : "system" ,
    "content" : system_prompt

    }
    message_user= {
    "role" : "user" ,
    "content" : user_prompt
    }

    messages=[message_system , message_user]
    response_format={
    "type" : "json_object"
    }
    response=client.chat.completions.create(model=model,messages=messages , response_format= response_format)
    raw_output= response.choices[0].message.content
    data = json.loads(raw_output)
    resume = Resume(**data) 
    return resume
from pypdf import PdfReader
from docx import Document 


def read_pdf(file_path):
    reader = PdfReader(file_path)  #creates a pdf reader obj. opens the pdf so python can access pages
    text= ""  #creates empty string. gradually add text extracted from ech page
    for page in reader.pages :
        page_text = page.extract_text()
        if page_text:
            text+= page_text+ "\n"
    return text        
def read_docx(file_path):
    document = Document(file_path)
    text=""
    for paragraph in document.paragraphs:
        if paragraph.text.strip(): #strip removes whitespaces from the beginning and end of a string.it also helps to check whether the para contains readable text
            text+= paragraph.text + "\n"
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:   #cell= column in python
                if cell.text.strip():
                    text +=cell.text + "\n"
    return text  
def read_resume(file_path):
    if file_path.suffix.lower() == ".pdf": #file_path.suffix = gets file extension. .lower= converts the extension to lower case
        return read_pdf(file_path)
    elif file_path.suffix.lower()==".docx":
        return read_docx(file_path)
    else:
        return None


resume_folder = Path("resumes") #creates an obj named path pointing to folder called resumes
if not resume_folder.exists(): 
    raise FileNotFoundError("Resumes folder does not exist") #check whether resume folder exist
if not any(resume_folder.iterdir()):
    raise ValueError("No resumes found in the folder")

all_results=[]

for file_path in resume_folder.iterdir():  #iterdir returns the content of the folder
    if file_path.suffix.lower() not in [".pdf", ".docx"]:
        continue
    print("\nProcessing :" , file_path)  #prints path of the file being processed
    resume_text = read_resume(file_path)  #extract txt from current pdf
    if not resume_text or not resume_text.strip():
        print("Could not extract text:", file_path)
        continue
    parsed_resume = parse_resume(resume_text)
    time.sleep(5) #repeated call se jam hojayega server-denial of service attack , aur log access nhi kar paayege
    result= final_score(job, parsed_resume)
    time.sleep(5)
    print("Score:" , result.score)
    all_results.append(
        {
            "name": parsed_resume.name,
            "score":result.score , 
            "details" : result.details

        }
    )
all_results.sort(
  key=lambda candidate: candidate["score"], #lambda is small anonymous func. default sorting order is ascending
   reverse=True  #descending

    )
top_2=all_results[:2] #list slicing
worst_2 = all_results[-2:] #selects last two elememts
print("TOP 2 CANDIDATES")
for candidate in top_2:
    print(
            candidate["name"],
            "-",
            candidate["score"],
            "%",
        )
    print(candidate["details"])
print("Lowest 2 candidates")
for candidate in worst_2:
    print(
                    candidate["name"],
                    "-",
                    candidate["score"],
                    "%",
                )
    print(candidate["details"])
        


