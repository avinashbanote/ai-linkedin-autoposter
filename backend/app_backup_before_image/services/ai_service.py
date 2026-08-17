from app.prompts.linkedin_prompt import build_linkedin_prompt


def generate_post(
    title: str,
    summary: str,
    source: str,
):
    """
    Generate a professional LinkedIn post.

    Current implementation:
    - Uses the existing LinkedIn prompt builder.
    - Generates a longer 10–20 line LinkedIn-style post.
    - Does not modify LinkedIn OAuth.
    - Does not modify scheduling.
    - Does not modify publishing.
    - Does not require any new API key.

    The AI API can be connected later without changing the
    rest of the application flow.
    """

    # ==========================================================
    # BUILD EXISTING AI PROMPT
    # ==========================================================

    prompt = build_linkedin_prompt(
        title,
        summary,
        source,
    )

    # ==========================================================
    # CLEAN INPUT
    # ==========================================================

    clean_title = (title or "").strip()
    clean_summary = (summary or "").strip()
    clean_source = (source or "").strip()

    if not clean_title:
        clean_title = "Latest Technology Update"

    if not clean_summary:
        clean_summary = (
            "This latest development highlights an important "
            "change in the technology landscape."
        )

    # ==========================================================
    # GENERATE PROFESSIONAL LINKEDIN CONTENT
    # ==========================================================

    generated_post = f"""
🚀 {clean_title}

Technology continues to evolve rapidly, and this latest development
shows how quickly the industry is changing.

{clean_summary}

Here are a few important takeaways from this development:

• It highlights the rapid growth of modern technology.
• It shows how innovation is changing the way people and businesses work.
• It creates new opportunities for professionals and developers.
• Staying updated with these changes is becoming increasingly important.

For developers and technology professionals, developments like this
are a reminder that continuous learning is one of the most valuable skills.

Understanding new technologies is not only about following trends.
It is also about learning how these technologies can solve real-world
problems and improve productivity.

The technology industry will continue to evolve, and the ability to
adapt and learn will remain an important advantage.

💡 What do you think about this development?
How do you see this technology changing the future?

#AI #Technology #Innovation #LinkedIn #Python
""".strip()

    # ==========================================================
    # RETURN RESULT
    # ==========================================================

    return {
        "prompt": prompt,
        "generated_post": generated_post,
    }