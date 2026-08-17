def build_linkedin_prompt(
    title: str,
    summary: str,
    source: str,
):
    return f"""
You are an expert LinkedIn content writer.

Write a professional LinkedIn post based on the news below.

Requirements:

- Start with an attention-grabbing hook.
- Write in a professional tone.
- Keep it between 150–250 words.
- Explain why this news matters.
- End with a question to increase engagement.
- Add 5 relevant hashtags.
- Do NOT mention that you are an AI.

News Title:
{title}

Summary:
{summary}

Source:
{source}
"""