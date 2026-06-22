"""Reusable prompt templates. The *client* LLM does the writing; these just
assemble the stored profile/resume + the target job into a good instruction."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .context import app
from .models import Profile


def _profile_block(profile: Profile) -> str:
    parts = []
    if profile.full_name:
        parts.append(f"Name: {profile.full_name}")
    if profile.headline:
        parts.append(f"Headline: {profile.headline}")
    if profile.skills:
        parts.append(f"Skills: {', '.join(profile.skills)}")
    if profile.years_experience is not None:
        parts.append(f"Years of experience: {profile.years_experience}")
    resume = profile.resume_text or "(no resume stored — ask the user for one)"
    parts.append(f"\nResume:\n{resume}")
    return "\n".join(parts)


def register_prompts(mcp: FastMCP) -> None:
    @mcp.prompt()
    def tailor_resume(job_description: str) -> str:
        """Tailor the stored resume to a specific job description."""
        profile = app(mcp.get_context()).profile.get()
        return (
            "You are an expert resume coach. Tailor the candidate's resume to the "
            "target job below. Keep it truthful, reorder and reword to surface the "
            "most relevant experience, and mirror key terms from the posting.\n\n"
            f"=== Candidate ===\n{_profile_block(profile)}\n\n"
            f"=== Target job ===\n{job_description}\n\n"
            "Produce: (1) a tailored resume, (2) a short list of gaps to address."
        )

    @mcp.prompt()
    def draft_cover_letter(job_id: int) -> str:
        """Draft a cover letter for a saved job using the stored profile."""
        ctx = app(mcp.get_context())
        profile = ctx.profile.get()
        job = next((j for j in ctx.applications.list_saved_jobs() if j.id == job_id), None)
        job_block = (
            f"{job.title} at {job.company or 'the company'}\n{job.description or ''}"
            if job
            else f"(no saved job with id {job_id}; ask the user to paste the posting)"
        )
        return (
            "Write a concise, specific cover letter (max ~250 words) for the job "
            "below, drawing on the candidate's background. Avoid clichés.\n\n"
            f"=== Candidate ===\n{_profile_block(profile)}\n\n"
            f"=== Job ===\n{job_block}"
        )

    @mcp.prompt()
    def application_followup_email(application_id: int) -> str:
        """Draft a polite follow-up email for a tracked application."""
        ctx = app(mcp.get_context())
        apps = {a.id: a for a in ctx.applications.list()}
        application = apps.get(application_id)
        if application is None:
            context_line = f"(no application with id {application_id})"
        else:
            job = next(
                (j for j in ctx.applications.list_saved_jobs() if j.id == application.job_id),
                None,
            )
            role = f"{job.title} at {job.company}" if job and job.company else "the role"
            context_line = (
                f"Application for {role}; current status: {application.status.value}; "
                f"applied: {application.applied_at}."
            )
        return (
            "Write a short, courteous follow-up email checking on the status of an "
            "application. Keep it under 120 words and professional.\n\n"
            f"Context: {context_line}"
        )
