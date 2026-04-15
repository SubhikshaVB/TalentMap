import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'config', '.env'))

from db import jobs_col, skills_col
from datetime import datetime, timedelta

CITIES = {
    "Bangalore":  [77.5946, 12.9716],
    "Chennai":    [80.2707, 13.0827],
    "Hyderabad":  [78.4867, 17.3850],
    "Mumbai":     [72.8777, 19.0760],
    "Pune":       [73.8567, 18.5204],
    "Delhi":      [77.1025, 28.7041],
    "Kolkata":    [88.3639, 22.5726],
    "Ahmedabad":  [72.5714, 23.0225],
    "Noida":      [77.3910, 28.5355],
    "Coimbatore": [76.9558, 11.0168]
}

ROLES = {
    "Data Analyst": {
        "skills": ["Python","SQL","Excel","Power BI","Tableau","Statistics","Pandas","NumPy","R","Data Visualization"],
        "salary": (300000, 1200000)
    },
    "ML Engineer": {
        "skills": ["Python","Machine Learning","Deep Learning","TensorFlow","PyTorch","Scikit-learn","NLP","Computer Vision","Keras","MLflow"],
        "salary": (600000, 2500000)
    },
    "Data Engineer": {
        "skills": ["Python","SQL","Spark","Hadoop","Kafka","Airflow","ETL","AWS","Azure","Databricks"],
        "salary": (500000, 2000000)
    },
    "Data Scientist": {
        "skills": ["Python","Machine Learning","Statistics","SQL","Pandas","NumPy","R","TensorFlow","NLP","Matplotlib"],
        "salary": (600000, 2200000)
    },
    "Backend Developer": {
        "skills": ["Python","Java","Node.js","REST API","MongoDB","PostgreSQL","Docker","AWS","Redis","Flask"],
        "salary": (400000, 1800000)
    },
    "Frontend Developer": {
        "skills": ["JavaScript","React","Vue","TypeScript","HTML","CSS","Redux","Next.js","Tailwind","Webpack"],
        "salary": (350000, 1500000)
    },
    "DevOps Engineer": {
        "skills": ["Docker","Kubernetes","AWS","Azure","CI/CD","Terraform","Linux","Jenkins","Ansible","Git"],
        "salary": (600000, 2200000)
    },
    "Full Stack Developer": {
        "skills": ["JavaScript","React","Node.js","MongoDB","Python","REST API","HTML","CSS","Git","Docker"],
        "salary": (400000, 1800000)
    },
    "Cloud Architect": {
        "skills": ["AWS","Azure","GCP","Kubernetes","Docker","Terraform","Linux","Security","Networking","DevOps"],
        "salary": (1000000, 4000000)
    },
    "Business Analyst": {
        "skills": ["SQL","Excel","Power BI","Tableau","Python","Statistics","Requirements Analysis","JIRA","Agile","Communication"],
        "salary": (350000, 1200000)
    }
}

COMPANIES = [
    "Zoho Corp","Infosys","TCS","Wipro","HCL Technologies",
    "Tech Mahindra","Cognizant","Capgemini","Accenture","IBM India",
    "Google India","Microsoft India","Amazon India","Flipkart","Swiggy",
    "Zomato","Ola","Paytm","BYJU's","Freshworks",
    "Razorpay","PhonePe","Meesho","Zepto","CRED",
    "Nykaa","BigBasket","Dream11","MakeMyTrip","PolicyBazaar"
]

EXPERIENCE = ["0-1 years","1-3 years","3-5 years","5-8 years","8+ years"]
JOB_TYPES  = ["Full-time","Remote","Hybrid","Contract"]

def random_date():
    days_ago = random.randint(1, 85)
    return datetime.utcnow() - timedelta(days=days_ago)

def generate_jobs(n=800):
    jobs = []
    for _ in range(n):
        role     = random.choice(list(ROLES.keys()))
        role_data = ROLES[role]
        city     = random.choice(list(CITIES.keys()))
        coords   = CITIES[city]
        company  = random.choice(COMPANIES)
        exp      = random.choice(EXPERIENCE)
        jtype    = random.choice(JOB_TYPES)

        num_skills = random.randint(3, 7)
        skills = random.sample(role_data["skills"], min(num_skills, len(role_data["skills"])))

        sal_min = random.randint(
            role_data["salary"][0] // 100000,
            role_data["salary"][1] // 200000
        ) * 100000
        sal_max = sal_min + random.randint(2, 8) * 100000

        jobs.append({
            "title":          role,
            "company":        company,
            "location":       city,
            "coordinates": {
                "type":        "Point",
                "coordinates": [
                    coords[0] + random.uniform(-0.1, 0.1),
                    coords[1] + random.uniform(-0.1, 0.1)
                ]
            },
            "skills_required": skills,
            "salary_min":      int(sal_min),
            "salary_max":      int(sal_max),
            "experience":      exp,
            "job_type":        jtype,
            "posted_date":     random_date(),
            "description":     f"We are looking for a skilled {role} to join {company} in {city}. You will work with {', '.join(skills[:3])} and more."
        })
    return jobs

def generate_skills_graph():
    graph = [
        {"skill": "Python",         "related_skills": ["Pandas","NumPy","Flask","Django","Machine Learning","Scikit-learn"]},
        {"skill": "Machine Learning","related_skills": ["Python","Deep Learning","TensorFlow","PyTorch","Statistics","Scikit-learn"]},
        {"skill": "Deep Learning",  "related_skills": ["Machine Learning","TensorFlow","PyTorch","NLP","Computer Vision","Keras"]},
        {"skill": "SQL",            "related_skills": ["PostgreSQL","MySQL","Data Analysis","Power BI","Tableau","ETL"]},
        {"skill": "React",          "related_skills": ["JavaScript","TypeScript","Redux","Next.js","HTML","CSS"]},
        {"skill": "JavaScript",     "related_skills": ["React","Node.js","TypeScript","Vue","HTML","CSS"]},
        {"skill": "Docker",         "related_skills": ["Kubernetes","DevOps","AWS","CI/CD","Linux","Terraform"]},
        {"skill": "AWS",            "related_skills": ["Cloud","Docker","Kubernetes","Terraform","Azure","DevOps"]},
        {"skill": "Spark",          "related_skills": ["Hadoop","Python","Kafka","ETL","Data Engineering","Airflow"]},
        {"skill": "TensorFlow",     "related_skills": ["Deep Learning","Python","Keras","PyTorch","Machine Learning","NLP"]},
        {"skill": "Pandas",         "related_skills": ["Python","NumPy","Data Analysis","Matplotlib","Scikit-learn","SQL"]},
        {"skill": "Kubernetes",     "related_skills": ["Docker","DevOps","AWS","Terraform","CI/CD","Linux"]},
        {"skill": "NLP",            "related_skills": ["Deep Learning","Python","TensorFlow","PyTorch","Machine Learning","NLTK"]},
        {"skill": "Power BI",       "related_skills": ["SQL","Excel","Tableau","Data Visualization","Business Analysis","Python"]},
        {"skill": "Kafka",          "related_skills": ["Spark","Data Engineering","Python","ETL","Airflow","Hadoop"]},
    ]
    return graph

print("Generating 800 job postings...")
jobs_col.drop()
jobs = generate_jobs(800)
jobs_col.insert_many(jobs)
print(f"Inserted {len(jobs)} jobs")

print("Building skills graph...")
skills_col.drop()
skills_col.insert_many(generate_skills_graph())
print(f"Inserted skills graph with {len(generate_skills_graph())} nodes")

print("\nTalentMap DB is ready!")