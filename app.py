# app.py
import streamlit as st
import anthropic
import time
from fpdf import FPDF

#Page Config
st.set_page_config(page_title="AI Resume Tailor", page_icon="💸", layout="centered")

# Basic Authentication
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    st.title("🔒 Access Restricted")
    user_password = st.text_input("Enter the access password:", type="password")
    if st.button("Unlock Tool"):
        if user_password == st.secrets["APP_PASSWORD"]:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
    st.stop()

#Initialize Claude using Secrets
client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

st.title("Resume Tailoring Assistant (Because your sister is awesome)")
st.write("Paste a job description below to align your experience.")

#User Inputs
# Hardcode your actual master resume text inside the triple quotes below so they don't have to re-paste it.
MASTER_RESUME = """
[
Konnor P. Cavanaugh

6706 East 105th Street Tulsa, Oklahoma 74133
(918)-809-9257, email: kpcav1@gmail.com


Education:						GPA - 3.56 unweighted, 3.7 weighted
Metro Christian Academy High School		College classes taken -
Tulsa, Oklahoma					-   Comp 1, JBU
Graduate May 2026					-   US History, ORU
							
Work Experience: 
Self-Employed, Car & Motorcycle Repair, Tulsa
June 2023 - Present
Repairing damaged vehicles and restoring them to factory condition, typically buy cars from auctions and/or online and selling for a profit

G&K Mobile Detailing, Tulsa
May 2025-Present
Co-founded a successful mobile car-detailing business, cleaning cars and vehicles in depth inside and out, serviced 25+ clients, advertised on social media as well as spread through family and friends


Service:
Kamp Kanakuk Mi-7 program, a week of service keeping campgrounds clean and campers happy (2025), Tim Tebow Night to Shine program, a prom event for those with special needs (2024-26), Coached Elementary and Middle school Metro students at MCA youth soccer camp (2023-25), The Park Church mission trip to Houston, spent time with younger kids in need (2025), Assisted at Metro Christians block party event for the community, handed out candy to the kids on Halloween (2023-24) 

Activities and Achievements:
-    Football soccer (2022-present)			-    American Sign Language Club Treasurer 
-    All-District Soccer Player (2025)		  	     (2023-24) 			
-    Oklahoma Association of Student 		-    Student Council Chaplain	
Council BASIC training camp (2025)			-    Homecoming Court nominee (2023)
-    Senior Homecoming King (2025)			-    Price Brattin Senior of the Month (Dec) 
						
"""

st.subheader("Target Job Parameters")
job_title = st.text_input("Job Title", placeholder="e.g., Senior Project Coordinator")
job_description = st.text_area("Paste the Job Description here:", height=250)

def generate_pdf(text_content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in text_content.split('\n'):
        clean_line = line.encode('latin-1', 'ignore').decode('latin-1')
        pdf.cell(0, 6, txt=clean_line, ln=True)
    return pdf.output()


MAX_REQUESTS = 1
TIME_WINDOW = 60  # in seconds

# Initialize a tracking list in the user's session (unless it already exists)
if "request_timestamps" not in st.session_state:
    st.session_state["request_timestamps"] = []
else:
    # CHECK THE RATE LIMIT
    current_time = time.time()
    
    # Clean timestamps older than 60s
    st.session_state["request_timestamps"] = [
        t for t in st.session_state["request_timestamps"] if current_time - t < TIME_WINDOW
    ]
    
    # check threshold
    if len(st.session_state["request_timestamps"]) >= MAX_REQUESTS:
        oldest_request = st.session_state["request_timestamps"][0]
        seconds_left = int(TIME_WINDOW - (current_time - oldest_request))
        st.error(f"Rate limit exceeded. Please wait {seconds_left} seconds before generating another resume.")
    else:
        # log successful click timestamp
        st.session_state["request_timestamps"].append(current_time)
            
# Trigger
if st.button("Generate Tailored Resume", type="primary"):
    if not job_description:
        st.warning("Please provide a job description to initiate the optimization process.")
    else:
        with st.spinner("Claude is analyzing requirements and rewriting keywords..."):
            try:
                # System instructions for preventing AI hallucinations
                prompt_content = f"""
                You are an expert technical resume writer. Your task is to customize the provided Master Resume to align perfectly with the target Job Description.
                
                Guidelines:
                1. Do not invent false experience, tools, metrics, or certifications.
                2. Dynamically prioritize and highlight the skills, tools, and technical competencies listed in the Master Resume that map directly to the target responsibilities.
                3. Rewrite bullet points to mirror the professional vocabulary and action verbs used in the job description while maintaining the truth of the original metrics.
                4. Make resume universally ATS-friendly by ensuring all formatting is simple and consistent, and that keywords are naturally integrated.
                5. Make candidate as appealing as possible.
                6. Output ONLY the beautifully formatted markdown of the new resume. Do not include any chat commentary or conversational padding.
                
                Target Job Title: {job_title}
                
                Target Job Description:
                {job_description}
                
                Master Resume Base:
                {MASTER_RESUME}
                """

                # Call Claude
                message = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=4000,
                    temperature=0.2,
                    messages=[
                        {"role": "user", "content": prompt_content}
                    ]
                )
                
                # Extract output response string
                customized_resume = message.content[0].text
                
                st.success("Optimization Complete")
                st.markdown("### Your Tailored Resume")
                st.markdown(customized_resume)

                # Add download option for markdown text file
                col1, col2 = st.columns(2)

                with col1:
                    st.download_button(
                        label="Download Markdown File",
                        data=customized_resume,
                        file_name=f"Resume_{job_title.replace(' ', '_') if job_title else 'Tailored'}.md",
                        mime="text/markdown"
                    )

                with col2:
                    pdf_bytes = generate_pdf(customized_resume)
                    st.download_button(
                        label="Download PDF Version 📄",
                        data=bytes(pdf_bytes),
                        file_name=f"Resume_{job_title.replace(' ', '_') if job_title else 'Tailored'}.pdf",
                        mime="application/pdf"
                    )
            except Exception as e:
                    st.error(f"An infrastructure error occurred during generation: {e}")