import json
from anthropic import AsyncAnthropic
from app.config import settings
from loguru import logger


client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

USER_PROFILE = {
    "name": "Sonakshi Sharma",
    "university": "Rutgers University Honors College",
    "major": "Computer Science + Data Science, Statistics Minor",
    "background": [
        "Cornell Break Through Tech AI Fellow",
        "Medical AI Research",
        "Energy Forecasting Research",
        "Agentic AI Research",
        "Honors College Peer Mentor",
    ],
    "target_roles": [
        "Machine Learning Engineer Intern",
        "AI Engineer Intern",
        "Data Science Intern",
        "Software Engineer Intern",
        "Technology Summer Analyst",
        "Quantitative Technology Intern",
    ],
}


async def generate_connection_note(
    contact_name: str,
    contact_role: str,
    contact_company: str,
    contact_university: str | None,
    contact_headline: str | None,
    contact_recent_post: str | None,
    is_rutgers_alum: bool,
    is_recruiter: bool,
) -> dict:
    """Generate a personalized LinkedIn connection note under 300 characters."""

    context_parts = []
    if is_rutgers_alum:
        context_parts.append(f"They attended Rutgers University (shared alma mater)")
    if contact_headline:
        context_parts.append(f"Their headline: {contact_headline}")
    if contact_recent_post:
        context_parts.append(f"Recent post/content: {contact_recent_post[:200]}")
    context = "\n".join(context_parts) if context_parts else "No additional context"

    prompt = f"""You are writing a LinkedIn connection request note for Sonakshi Sharma, a Rutgers Honors College CS+Data Science student with Cornell AI Fellowship experience and AI/ML research background.

Target contact:
- Name: {contact_name}
- Role: {contact_role} at {contact_company}
- University: {contact_university or 'Unknown'}
- Context: {context}

Rules:
1. MUST be under 300 characters total (count carefully)
2. NEVER mention internship, job, referral, or hiring
3. Sound genuine and human, not template-like
4. Reference something specific about them when possible
5. Focus on learning from their experience or shared interest
6. If Rutgers alum, reference that connection naturally

Output a JSON object:
{{
  "note": "the connection note text",
  "character_count": number,
  "personalization_factors": ["factor1", "factor2"],
  "confidence_score": 0.0-1.0
}}"""

    response = await client.messages.create(
        model=settings.DEFAULT_AI_MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    # Extract JSON from response
    start = text.find("{")
    end = text.rfind("}") + 1
    result = json.loads(text[start:end])

    # Safety: enforce 300 char limit
    if len(result["note"]) > 300:
        result["note"] = result["note"][:297] + "..."
    result["character_count"] = len(result["note"])
    return result


async def score_job_match(
    job_title: str,
    job_description: str,
    company_name: str,
) -> dict:
    """Score how well a job matches the user's profile."""

    prompt = f"""Rate how well this job matches Sonakshi Sharma's profile.

Profile:
- Rutgers Honors College, CS + Data Science + Statistics
- Cornell Break Through Tech AI Fellow
- Research: Medical AI, Energy Forecasting, Agentic AI
- Target: ML/AI/DS/SWE/TA roles at top tech and finance companies

Job: {job_title} at {company_name}
Description: {job_description[:2000]}

Output JSON:
{{
  "match_score": 0-100,
  "match_reasons": ["reason1", "reason2", "reason3"],
  "role_type": "ML|AI|DS|SWE|TA|QT|other",
  "key_requirements": ["req1", "req2"],
  "missing_qualifications": ["gap1"],
  "recommendation": "strong_apply|apply|consider|skip"
}}"""

    response = await client.messages.create(
        model=settings.DEFAULT_AI_MODEL,
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    return json.loads(text[start:end])


async def generate_follow_up_message(
    contact_name: str,
    contact_role: str,
    contact_company: str,
    follow_up_type: str,
    day_offset: int,
    conversation_history: list[dict] | None = None,
    application_role: str | None = None,
) -> dict:
    """Generate context-aware follow-up messages."""

    type_instructions = {
        "thank_you": "A warm thank you for connecting. Keep it brief (2-3 sentences). Ask one open-ended question about their career journey.",
        "career_question": "A thoughtful question about their career path or experience in their role/team. Shows genuine curiosity.",
        "share_project": "Briefly mention a relevant project (AI research, energy forecasting, or ML work) and relate it to something at their company.",
        "mention_application": f"Naturally mention you've applied for {application_role or 'a role'} at their company. Keep it low-pressure.",
        "referral_request": "A polite, easy-to-decline referral request after meaningful interaction. Include: appreciation, why the company, why the role, your fit, easy opt-out.",
    }

    history_text = ""
    if conversation_history:
        history_text = "\n".join([f"{m['direction']}: {m['content']}" for m in conversation_history[-4:]])

    prompt = f"""Write a LinkedIn follow-up message for Sonakshi Sharma.

Contact: {contact_name}, {contact_role} at {contact_company}
Follow-up type: {follow_up_type} (Day {day_offset} after connecting)
Goal: {type_instructions.get(follow_up_type, 'Professional follow-up')}

{f'Conversation history:{chr(10)}{history_text}' if history_text else ''}

Rules:
- Sound natural and human
- Be specific to their role/company when possible
- Never be pushy or desperate
- Under 150 words
- No emojis

Output JSON:
{{
  "message": "the message text",
  "word_count": number,
  "tone": "warm|professional|casual",
  "confidence": 0.0-1.0
}}"""

    response = await client.messages.create(
        model=settings.DEFAULT_AI_MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    return json.loads(text[start:end])


async def generate_company_research(company_name: str, role: str) -> dict:
    """Generate company research brief for interview prep."""

    prompt = f"""Generate a concise research brief for {company_name} for a {role} interview.

Output JSON:
{{
  "company_overview": "2-3 sentence overview",
  "tech_stack": ["tech1", "tech2"],
  "recent_news": ["news1", "news2"],
  "culture_highlights": ["highlight1", "highlight2"],
  "interview_tips": ["tip1", "tip2", "tip3"],
  "why_this_company": "1-2 sentences Sonakshi can use",
  "sample_questions": ["q1", "q2", "q3"]
}}"""

    response = await client.messages.create(
        model=settings.DEFAULT_AI_MODEL,
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    return json.loads(text[start:end])


async def score_prospect(contact_data: dict) -> int:
    """Calculate priority score for a LinkedIn contact."""
    score = 0
    if contact_data.get("is_rutgers_alum"):
        score += 50
    if contact_data.get("is_recruiter"):
        score += 40
    if contact_data.get("is_engineering_manager"):
        score += 20
    if contact_data.get("is_active_poster"):
        score += 15
    tenure = contact_data.get("tenure_years", 0) or 0
    if tenure >= 5:
        score += 10
    if contact_data.get("ai_ml_team"):
        score += 10
    mutual = contact_data.get("mutual_connections", 0) or 0
    if mutual > 0:
        score += 5
    if contact_data.get("is_director"):
        score += 5
    return score
