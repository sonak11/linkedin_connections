"""AI service — uses Claude when ANTHROPIC_API_KEY is set, free templates otherwise.

All functions work without any API key. Set ANTHROPIC_API_KEY in .env only if
you want richer, more personalized output. The template fallbacks are solid.
"""
import json
import random
from app.config import settings
from loguru import logger


def _ai_enabled() -> bool:
    return bool(settings.ANTHROPIC_API_KEY and settings.ANTHROPIC_API_KEY.startswith("sk-ant-"))


def _get_client():
    from anthropic import AsyncAnthropic
    return AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)


# ──────────────────────────────────────────────
# CONNECTION NOTE GENERATION
# ──────────────────────────────────────────────

_NOTE_TEMPLATES_RUTGERS = [
    "Hi {first}, fellow Scarlet Knight here! I'm in CS+Data Science at Rutgers Honors working on AI/ML research and noticed your path to {role} at {company}. Would love to connect and hear about your experience.",
    "Hi {first}, I came across your profile and was inspired by your journey from Rutgers into {role} at {company}. I'm a CS+DS student at Rutgers Honors with AI research experience. Would love to connect!",
    "Hi {first}, as a fellow Rutgers alum I noticed your work as {role} at {company}. I'm currently in Rutgers Honors doing AI/ML research and would love to learn from your experience.",
]

_NOTE_TEMPLATES_RECRUITER = [
    "Hi {first}, I'm a junior at Rutgers Honors studying CS+Data Science with AI/ML research experience. I've been following {company}'s work and would love to connect to learn more about the team.",
    "Hi {first}, I came across your profile while researching {company}. I'm a CS+DS student at Rutgers Honors with Cornell AI Fellowship experience. Would love to connect!",
    "Hi {first}, I'm a Rutgers Honors CS+Data Science student conducting AI research and would love to connect to learn more about {company}'s culture and team.",
]

_NOTE_TEMPLATES_AIML = [
    "Hi {first}, your work in {role} at {company} caught my attention. I'm conducting ML research at Rutgers Honors—energy forecasting and medical AI—and would love to connect and learn from your experience in the space.",
    "Hi {first}, I've been following {company}'s AI work and your background as {role} stood out. I'm a CS+DS student at Rutgers Honors with AI research experience and would love to connect.",
]

_NOTE_TEMPLATES_GENERAL = [
    "Hi {first}, I came across your profile and was drawn to your work as {role} at {company}. I'm a CS+Data Science student at Rutgers Honors with AI/ML research background. Would love to connect!",
    "Hi {first}, I've been researching {company} and noticed your role as {role}. I'm a junior at Rutgers Honors in CS+Data Science with AI fellowship experience. Would love to connect.",
    "Hi {first}, your experience as {role} at {company} caught my eye. I'm a Rutgers Honors CS+DS student with AI/ML research experience and would love to learn from your journey.",
]


def _template_connection_note(
    contact_name: str,
    contact_role: str,
    contact_company: str,
    is_rutgers_alum: bool,
    is_recruiter: bool,
    ai_ml_team: bool,
) -> dict:
    first = contact_name.split()[0] if contact_name else "there"
    role = (contact_role or "your role").split(" at ")[0]

    if is_rutgers_alum:
        pool = _NOTE_TEMPLATES_RUTGERS
        factors = ["Rutgers connection", "shared alma mater"]
    elif is_recruiter:
        pool = _NOTE_TEMPLATES_RECRUITER
        factors = ["Recruiter targeting", "company research"]
    elif ai_ml_team:
        pool = _NOTE_TEMPLATES_AIML
        factors = ["AI/ML team alignment", "research background"]
    else:
        pool = _NOTE_TEMPLATES_GENERAL
        factors = ["CS+DS background", "company interest"]

    note = random.choice(pool).format(
        first=first, role=role, company=contact_company or "your company"
    )

    # Enforce 300-char limit (templates are designed to fit but trim as safety)
    if len(note) > 300:
        note = note[:297] + "..."

    return {
        "note": note,
        "character_count": len(note),
        "personalization_factors": factors,
        "confidence_score": 0.72,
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
    ai_ml_team: bool = False,
) -> dict:
    """Generate a personalized LinkedIn connection note under 300 characters.
    Uses Claude when ANTHROPIC_API_KEY is set, free templates otherwise.
    """
    if not _ai_enabled():
        return _template_connection_note(
            contact_name, contact_role, contact_company,
            is_rutgers_alum, is_recruiter, ai_ml_team,
        )

    context_parts = []
    if is_rutgers_alum:
        context_parts.append("They attended Rutgers University (shared alma mater)")
    if contact_headline:
        context_parts.append(f"Their headline: {contact_headline}")
    if contact_recent_post:
        context_parts.append(f"Recent post: {contact_recent_post[:200]}")
    context = "\n".join(context_parts) if context_parts else "No additional context"

    prompt = f"""Write a LinkedIn connection request note for Sonakshi Sharma.
She is a Rutgers Honors CS+Data Science student, Cornell Break Through Tech AI Fellow,
with AI/ML research experience (medical AI, energy forecasting, agentic AI).

Contact: {contact_name}, {contact_role} at {contact_company or 'their company'}
University: {contact_university or 'Unknown'}
Context: {context}

Rules:
1. Under 300 characters total
2. Never mention internship, job, referral, or hiring
3. Sound genuine, not templated
4. Reference something specific when possible
5. Focus on learning or shared interest

Output JSON only:
{{"note": "...", "character_count": 0, "personalization_factors": [], "confidence_score": 0.0}}"""

    try:
        client = _get_client()
        response = await client.messages.create(
            model=settings.DEFAULT_AI_MODEL,
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        start, end = text.find("{"), text.rfind("}") + 1
        result = json.loads(text[start:end])
        if len(result["note"]) > 300:
            result["note"] = result["note"][:297] + "..."
        result["character_count"] = len(result["note"])
        return result
    except Exception as e:
        logger.warning(f"Claude note generation failed, using template: {e}")
        return _template_connection_note(
            contact_name, contact_role, contact_company,
            is_rutgers_alum, is_recruiter, ai_ml_team,
        )


# ──────────────────────────────────────────────
# JOB MATCH SCORING
# ──────────────────────────────────────────────

_ML_KEYWORDS = {"machine learning", "ml engineer", "ml intern", "deep learning", "mlops"}
_AI_KEYWORDS = {"ai engineer", "artificial intelligence", "ai research", "llm", "nlp"}
_DS_KEYWORDS = {"data science", "data scientist", "data analyst", "analytics engineer"}
_SWE_KEYWORDS = {"software engineer", "software developer", "swe", "full stack", "backend", "frontend"}
_TA_KEYWORDS = {"technology analyst", "tech analyst", "summer analyst", "technology associate"}
_QT_KEYWORDS = {"quant", "quantitative", "algorithmic", "trading systems"}

_POSITIVE_DESC = {"python", "pytorch", "tensorflow", "scikit", "pandas", "sql", "spark", "kubernetes", "aws", "gcp", "mlflow"}
_NEGATIVE_TITLE = {"senior", "staff", "principal", "lead", "director", "manager", "vp", "head of"}
_NEGATIVE_DESC = {"phd required", "doctoral", "10+ years", "8+ years"}


def score_job_match_free(job_title: str, job_description: str, company_name: str) -> dict:
    """Keyword-based job match scoring. Completely free."""
    title = job_title.lower()
    desc = (job_description or "").lower()
    score = 0
    reasons = []
    role_type = "SWE"

    # Senior-level penalty (apply early — skip if matched)
    if any(k in title for k in _NEGATIVE_TITLE):
        return {
            "match_score": 0,
            "match_reasons": ["Senior-level role not suitable for internship"],
            "role_type": "other",
            "recommendation": "skip",
        }

    # Role type detection
    if any(k in title for k in _ML_KEYWORDS):
        score += 35; reasons.append("ML role matches research background"); role_type = "ML"
    elif any(k in title for k in _AI_KEYWORDS):
        score += 35; reasons.append("AI role aligns with Cornell AI Fellowship"); role_type = "AI"
    elif any(k in title for k in _DS_KEYWORDS):
        score += 30; reasons.append("Data Science matches DS major"); role_type = "DS"
    elif any(k in title for k in _TA_KEYWORDS):
        score += 28; reasons.append("Technology Analyst role matches target companies"); role_type = "TA"
    elif any(k in title for k in _QT_KEYWORDS):
        score += 25; reasons.append("Quant role suits Statistics minor"); role_type = "QT"
    elif any(k in title for k in _SWE_KEYWORDS):
        score += 22; reasons.append("SWE role matches CS degree"); role_type = "SWE"
    else:
        score += 10

    # Internship signal
    if "intern" in title:
        score += 20; reasons.append("Explicitly an internship")
    elif "intern" in desc[:500]:
        score += 12

    # Summer program signal
    if any(k in desc for k in ["summer 2027", "summer 2026", "summer internship"]):
        score += 8; reasons.append("Summer program")

    # Tech stack alignment
    matches = [k for k in _POSITIVE_DESC if k in desc]
    if matches:
        score += min(len(matches) * 3, 12)
        reasons.append(f"Tech overlap: {', '.join(matches[:3])}")

    # Description ML/AI content
    if any(k in desc for k in ["machine learning", "deep learning", "neural", "nlp", "large language"]):
        score += 8; reasons.append("ML/AI content in description")

    # Negative signals in description
    if any(k in desc for k in _NEGATIVE_DESC):
        score -= 20; reasons.append("May require advanced degree or years of experience")

    score = max(0, min(100, score))
    recommendation = (
        "strong_apply" if score >= 80 else
        "apply" if score >= 62 else
        "consider" if score >= 45 else
        "skip"
    )
    return {
        "match_score": score,
        "match_reasons": reasons,
        "role_type": role_type,
        "recommendation": recommendation,
    }


async def score_job_match(job_title: str, job_description: str, company_name: str) -> dict:
    """Score job match. Uses Claude if key is set, keyword scoring otherwise."""
    if not _ai_enabled():
        return score_job_match_free(job_title, job_description, company_name)

    prompt = f"""Rate how well this job matches Sonakshi Sharma's profile.
Profile: Rutgers Honors CS+Data Science+Statistics, Cornell AI Fellow,
AI/ML research (medical AI, energy forecasting, agentic AI).

Job: {job_title} at {company_name}
Description: {job_description[:1500]}

Output JSON only:
{{"match_score": 0-100, "match_reasons": [], "role_type": "ML|AI|DS|SWE|TA|QT|other", "recommendation": "strong_apply|apply|consider|skip"}}"""

    try:
        client = _get_client()
        response = await client.messages.create(
            model=settings.DEFAULT_AI_MODEL,
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        start, end = text.find("{"), text.rfind("}") + 1
        return json.loads(text[start:end])
    except Exception as e:
        logger.warning(f"Claude scoring failed, using keyword scoring: {e}")
        return score_job_match_free(job_title, job_description, company_name)


# ──────────────────────────────────────────────
# FOLLOW-UP MESSAGE GENERATION
# ──────────────────────────────────────────────

_FOLLOW_UP_TEMPLATES: dict[str, list[str]] = {
    "thank_you": [
        "Hi {name}, thank you for connecting! I've been following {company}'s work and would love to learn from someone with your experience. What's been the most rewarding part of your role there?",
        "Hi {name}, really appreciate you accepting my connection! I've been interested in {company}'s work and your background is genuinely impressive. What do you enjoy most about your current role?",
    ],
    "career_question": [
        "Hi {name}, I've been thinking about your path to {role} at {company}. I'm navigating my own early career in CS+AI research and would love to hear—what's been the most valuable skill you've developed so far?",
        "Hi {name}, hope you're doing well! As someone on a similar technical path, I'd love to know: what advice would you give a CS student getting into AI/ML research today?",
    ],
    "share_project": [
        "Hi {name}, wanted to share something I've been working on—an energy forecasting model using ML techniques. Given {company}'s work in this space, I'd be curious whether any of the approaches resonate. Happy to share more if useful!",
        "Hi {name}, I recently wrapped up a medical AI research project and thought of your team at {company}. The problem of applying ML to real-world constraints felt relevant. Would love to hear your perspective if you have a moment.",
    ],
    "mention_application": [
        "Hi {name}, I wanted to keep you in the loop—I recently applied for {role} at {company}. Your insights about the team have been really helpful as I've been preparing. No pressure at all, just wanted to share!",
        "Hi {name}, hope things are going well! I recently submitted an application for {role} at {company} and genuinely feel it's a strong fit given my AI/ML background. Wanted to let you know and thank you again for your time.",
    ],
    "referral_request": [
        "Hi {name}, I truly appreciate the conversations we've had. I applied for {role} at {company} and believe my background in AI/ML research and CS+Data Science at Rutgers aligns well with what the team is looking for. If you're comfortable referring me, I would genuinely appreciate it—but absolutely no pressure if not. Thank you either way.",
        "Hi {name}, thank you again for your guidance. I applied for {role} at {company} and feel it's a strong match given my research experience. If you're open to referring me I'd be so grateful, but no worries at all if not. I appreciate you more than I can say.",
    ],
}


def _template_follow_up(
    contact_name: str,
    contact_role: str,
    contact_company: str,
    follow_up_type: str,
    application_role: str | None,
) -> dict:
    first = contact_name.split()[0] if contact_name else "there"
    company = contact_company or "your company"
    role = application_role or (contact_role or "the role")
    pool = _FOLLOW_UP_TEMPLATES.get(follow_up_type, _FOLLOW_UP_TEMPLATES["thank_you"])
    message = random.choice(pool).format(name=first, role=role, company=company)
    return {
        "message": message,
        "word_count": len(message.split()),
        "tone": "warm",
        "confidence": 0.70,
    }


async def generate_follow_up_message(
    contact_name: str,
    contact_role: str,
    contact_company: str,
    follow_up_type: str,
    day_offset: int,
    conversation_history: list[dict] | None = None,
    application_role: str | None = None,
) -> dict:
    """Generate follow-up message. Uses Claude if key is set, templates otherwise."""
    if not _ai_enabled():
        return _template_follow_up(
            contact_name, contact_role, contact_company, follow_up_type, application_role
        )

    type_instructions = {
        "thank_you": "Warm thank-you for connecting, one open question about their journey.",
        "career_question": "Thoughtful question about their career path. Show genuine curiosity.",
        "share_project": "Briefly mention an AI/ML or data project and relate it to their company.",
        "mention_application": f"Low-pressure mention of applying for {application_role or 'a role'}.",
        "referral_request": "Polite referral request: appreciation, why company, why role, easy opt-out.",
    }
    history_text = ""
    if conversation_history:
        history_text = "\n".join([f"{m['direction']}: {m['content']}" for m in conversation_history[-4:]])

    prompt = f"""Write a LinkedIn follow-up for Sonakshi Sharma (Rutgers Honors CS+DS, Cornell AI Fellow).

Contact: {contact_name}, {contact_role} at {contact_company}
Type: {follow_up_type} (day {day_offset})
Goal: {type_instructions.get(follow_up_type, '')}
{f'Prior messages:{chr(10)}{history_text}' if history_text else ''}

Rules: natural, specific, under 120 words, no emojis, not pushy.
Output JSON only: {{"message": "...", "word_count": 0, "tone": "warm", "confidence": 0.0}}"""

    try:
        client = _get_client()
        response = await client.messages.create(
            model=settings.DEFAULT_AI_MODEL,
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        start, end = text.find("{"), text.rfind("}") + 1
        return json.loads(text[start:end])
    except Exception as e:
        logger.warning(f"Claude follow-up failed, using template: {e}")
        return _template_follow_up(
            contact_name, contact_role, contact_company, follow_up_type, application_role
        )


# ──────────────────────────────────────────────
# COMPANY RESEARCH
# ──────────────────────────────────────────────

_COMPANY_PROFILES: dict[str, dict] = {
    "google": {
        "tech_stack": ["Python", "C++", "Go", "TensorFlow", "Kubernetes", "BigQuery"],
        "culture_highlights": ["20% time for side projects", "OKR-driven culture", "Strong internal mobility"],
        "why_this_company": "Google's scale of AI research and the breadth of real-world problems you can work on is unmatched—from search to health AI to climate.",
    },
    "microsoft": {
        "tech_stack": ["Python", "C#", "Azure", "PyTorch", "TypeScript", "Kubernetes"],
        "culture_highlights": ["Growth mindset culture (Satya Nadella)", "Strong Azure AI platform", "Large intern cohorts"],
        "why_this_company": "Microsoft's commitment to responsible AI and the Azure platform give engineers real leverage to build tools used by millions.",
    },
    "meta": {
        "tech_stack": ["Python", "PyTorch", "React", "Hack", "Presto", "Spark"],
        "culture_highlights": ["Move fast culture", "Open source contributions (PyTorch)", "Strong AI research (FAIR)"],
        "why_this_company": "Meta's investment in open AI research through FAIR and Llama, combined with product scale, creates a unique environment to do impactful ML work.",
    },
    "openai": {
        "tech_stack": ["Python", "PyTorch", "Kubernetes", "Triton", "CUDA"],
        "culture_highlights": ["Mission-driven (safe AGI)", "Small tight-knit teams", "High autonomy"],
        "why_this_company": "OpenAI is at the frontier of AI safety and capability research—the chance to contribute to work shaping the future of AI is genuinely rare.",
    },
    "anthropic": {
        "tech_stack": ["Python", "JAX", "PyTorch", "AWS", "Constitutional AI"],
        "culture_highlights": ["Safety-first research culture", "Interpretability focus", "Collaborative and rigorous"],
        "why_this_company": "Anthropic's focus on AI safety and interpretability aligns directly with my interest in building AI systems that are reliable and trustworthy.",
    },
    "goldman sachs": {
        "tech_stack": ["Java", "Python", "Slang (proprietary)", "Marquee platform", "SecDB"],
        "culture_highlights": ["Structured analyst program", "Strong alumni network", "Performance-driven"],
        "why_this_company": "Goldman's combination of quantitative rigor and technology innovation across markets makes it a unique place to apply data science to real financial problems.",
    },
    "morgan stanley": {
        "tech_stack": ["Java", "Python", "AWS", "Spark", "Institutional Securities platform"],
        "culture_highlights": ["Strong rotational programs", "Technology transformation initiative", "Mentorship culture"],
        "why_this_company": "Morgan Stanley's technology-first direction under recent leadership and its structured Technology Analyst program offer a great entry point into fintech.",
    },
    "jane street": {
        "tech_stack": ["OCaml", "Python", "Linux", "Custom trading infrastructure"],
        "culture_highlights": ["Intellectually rigorous", "Teaching culture", "Collaborative problem solving"],
        "why_this_company": "Jane Street's emphasis on rigorous quantitative thinking, combined with its unique OCaml-based systems, attracts the most intellectually curious engineers.",
    },
    "citadel": {
        "tech_stack": ["C++", "Python", "Kdb+/q", "Linux", "Custom HPC infrastructure"],
        "culture_highlights": ["Extremely performance-driven", "Data-intensive culture", "Strong compensation"],
        "why_this_company": "Citadel's use of cutting-edge quantitative research and machine learning on financial markets is a rare combination of academic rigor and real-world stakes.",
    },
    "palantir": {
        "tech_stack": ["Java", "Python", "TypeScript", "Spark", "Foundry platform", "AIP"],
        "culture_highlights": ["Deploy-focused (not just research)", "High ownership culture", "Forward Deployed Engineers"],
        "why_this_company": "Palantir's mission to build software that helps institutions solve real-world problems with data—from healthcare to defense—is uniquely impactful.",
    },
}

_DEFAULT_RESEARCH = {
    "tech_stack": ["Python", "SQL", "Machine Learning frameworks", "Cloud platforms"],
    "culture_highlights": ["Data-driven culture", "Innovation focus", "Collaborative teams"],
    "why_this_company": "I'm drawn to the company's commitment to using technology and data to solve meaningful problems at scale.",
}

_UNIVERSAL_INTERVIEW_TIPS = [
    "Research 2–3 recent company announcements or product launches and mention them",
    "Prepare STAR-format answers for behavioral questions (Situation, Task, Action, Result)",
    "Practice LeetCode medium problems, focusing on arrays, graphs, and DP",
    "Be ready to walk through your resume projects in technical depth",
    "Prepare 3 thoughtful questions to ask your interviewer",
    "Know your 'why this company' answer cold—make it specific",
]

_UNIVERSAL_QUESTIONS = [
    "Tell me about a technical project you built end-to-end and what you'd do differently",
    "Describe a time you had to learn something new quickly under pressure",
    "How do you approach debugging a system you've never seen before?",
    "Tell me about a time you disagreed with a teammate and how you resolved it",
    "What's a problem in the world you'd love to solve with AI/data?",
]


def _template_company_research(company_name: str, role: str) -> dict:
    key = company_name.lower()
    profile = next(
        (v for k, v in _COMPANY_PROFILES.items() if k in key),
        _DEFAULT_RESEARCH,
    )
    return {
        "company_overview": (
            f"{company_name} is a leading organization known for combining rigorous "
            f"technical excellence with real-world impact. The {role} role offers exposure to "
            f"large-scale systems and the chance to work alongside experienced engineers and researchers."
        ),
        "tech_stack": profile.get("tech_stack", _DEFAULT_RESEARCH["tech_stack"]),
        "recent_news": [
            f"Check {company_name}'s blog and LinkedIn for the latest announcements",
            "Review recent earnings calls or press releases (for public companies)",
            "Look up any recent AI/ML papers published by the team",
        ],
        "culture_highlights": profile.get("culture_highlights", _DEFAULT_RESEARCH["culture_highlights"]),
        "interview_tips": _UNIVERSAL_INTERVIEW_TIPS,
        "why_this_company": profile.get("why_this_company", _DEFAULT_RESEARCH["why_this_company"]),
        "sample_questions": _UNIVERSAL_QUESTIONS,
    }


async def generate_company_research(company_name: str, role: str) -> dict:
    """Generate company research brief. Uses Claude if key is set, templates otherwise."""
    if not _ai_enabled():
        return _template_company_research(company_name, role)

    prompt = f"""Research brief for {company_name}, role: {role}.
Output JSON only:
{{"company_overview": "...", "tech_stack": [], "recent_news": [], "culture_highlights": [], "interview_tips": [], "why_this_company": "...", "sample_questions": []}}"""

    try:
        client = _get_client()
        response = await client.messages.create(
            model=settings.DEFAULT_AI_MODEL,
            max_tokens=700,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        start, end = text.find("{"), text.rfind("}") + 1
        return json.loads(text[start:end])
    except Exception as e:
        logger.warning(f"Claude research failed, using template: {e}")
        return _template_company_research(company_name, role)


# ──────────────────────────────────────────────
# PROSPECT SCORING (always free — pure math)
# ──────────────────────────────────────────────

async def score_prospect(contact_data: dict) -> int:
    score = 0
    if contact_data.get("is_rutgers_alum"):
        score += 50
    if contact_data.get("is_recruiter"):
        score += 40
    if contact_data.get("is_engineering_manager"):
        score += 20
    if contact_data.get("is_active_poster"):
        score += 15
    if (contact_data.get("tenure_years") or 0) >= 5:
        score += 10
    if contact_data.get("ai_ml_team"):
        score += 10
    if (contact_data.get("mutual_connections") or 0) > 0:
        score += 5
    if contact_data.get("is_director"):
        score += 5
    return score
