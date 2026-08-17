import html
import re

from app.prompts.linkedin_prompt import build_linkedin_prompt


# ==========================================================
# TEXT CLEANING
# ==========================================================

def clean_text(value: str) -> str:
    """
    Clean RSS/article text before using it in a LinkedIn post.
    """

    if not value:
        return ""

    text = str(value)

    # Decode HTML entities:
    # &#8230; -> …
    # &amp;   -> &
    # &quot;  -> "
    text = html.unescape(text)

    # Remove HTML tags
    text = re.sub(
        r"<[^>]+>",
        " ",
        text,
    )

    # Remove incomplete RSS fragments
    text = re.sub(
        r"\[\s*…?\s*\]",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\[\s*\.{2,}\s*\]",
        "",
        text,
    )

    # Normalize whitespace
    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    # Remove spaces before punctuation
    text = re.sub(
        r"\s+([,.!?;:])",
        r"\1",
        text,
    )

    return text.strip()


# ==========================================================
# SUMMARY CLEANING
# ==========================================================

def clean_summary(summary: str) -> str:
    """
    Clean and normalize article summary.

    RSS feeds sometimes contain incomplete endings such as:
        "The company announced..."
        "The device comes with..."
        "The service will [..."

    We remove incomplete fragments instead of copying them
    directly into the LinkedIn post.
    """

    summary = clean_text(summary)

    if not summary:
        return ""

    # Remove common RSS truncation endings
    summary = re.sub(
        r"\s*\[\s*$",
        "",
        summary,
    )

    summary = re.sub(
        r"\s*\.\.\.\s*$",
        ".",
        summary,
    )

    summary = re.sub(
        r"\s*…\s*$",
        ".",
        summary,
    )

    # Remove unfinished bracket fragments
    summary = re.sub(
        r"\[[^\]]*$",
        "",
        summary,
    )

    summary = re.sub(
        r"\s+",
        " ",
        summary,
    )

    return summary.strip()


# ==========================================================
# SENTENCE EXTRACTION
# ==========================================================

def extract_sentences(text: str):
    """
    Split text into reasonably clean sentences.
    """

    if not text:
        return []

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text,
    )

    cleaned = []

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        if len(sentence) < 20:
            continue

        cleaned.append(sentence)

    return cleaned


# ==========================================================
# REMOVE GENERIC / UNSUPPORTED CLAIMS
# ==========================================================

def remove_unsupported_phrases(text: str) -> str:
    """
    Remove generic claims that frequently make the generated
    LinkedIn post sound artificial or introduce unsupported
    information.
    """

    replacements = {
        "Technology continues to evolve rapidly, and this latest development shows how quickly the industry is changing.": "",
        "Technology is becoming increasingly connected to everyday life, and this development is a good example of why reliability matters.": "",
        "Technology continues to change how people and businesses operate.": "",
        "The technology industry will continue to evolve.": "",
        "Continuous learning remains important as technology evolves.": "",
    }

    for old, new in replacements.items():

        text = text.replace(
            old,
            new,
        )

    return re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    ).strip()


# ==========================================================
# TITLE CLEANING
# ==========================================================

def clean_title(title: str) -> str:

    title = clean_text(title)

    if not title:

        return "Latest Technology Update"

    return title


# ==========================================================
# BUILD TAKEAWAYS
# ==========================================================

def build_takeaways(
    title: str,
    summary: str,
):
    """
    Create article-grounded takeaways.

    These are intentionally based on the article content instead
    of using generic statements such as:
        "Technology is changing rapidly."
    """

    sentences = extract_sentences(summary)

    takeaways = []

    for sentence in sentences:

        if len(sentence) > 180:

            sentence = (
                sentence[:177]
                + "..."
            )

        takeaways.append(sentence)

        if len(takeaways) >= 3:
            break

    # If summary contains too little information,
    # use the title without inventing details.

    if not takeaways:

        takeaways.append(
            title
        )

    return takeaways


# ==========================================================
# BUILD BIGGER PICTURE
# ==========================================================

def build_bigger_picture(
    title: str,
    summary: str,
):
    """
    Generate a neutral interpretation without introducing
    unsupported facts.
    """

    sentences = extract_sentences(summary)

    if not sentences:

        return (
            "The development is worth watching because "
            "it reflects how technology products and services "
            "continue to evolve."
        )

    first_sentence = sentences[0]

    return (
        "The bigger picture is that this development shows "
        "how product decisions, user expectations, and "
        "technology strategy can influence the way people "
        "interact with modern products and services."
    )


# ==========================================================
# HASHTAGS
# ==========================================================

def generate_hashtags(
    title: str,
    summary: str,
):
    """
    Generate simple topic-based hashtags.

    Avoids hard-coding #AI or #Python into every post.
    """

    text = (
        f"{title} {summary}"
    ).lower()

    hashtags = []

    keyword_map = [
        (
            "google",
            "#Google",
        ),
        (
            "pixel",
            "#GooglePixel",
        ),
        (
            "smartphone",
            "#Smartphones",
        ),
        (
            "phone",
            "#MobileTechnology",
        ),
        (
            "artificial intelligence",
            "#AI",
        ),
        (
            " ai ",
            "#AI",
        ),
        (
            "machine learning",
            "#MachineLearning",
        ),
        (
            "cybersecurity",
            "#Cybersecurity",
        ),
        (
            "security",
            "#TechSecurity",
        ),
        (
            "cloud",
            "#CloudComputing",
        ),
        (
            "aws",
            "#AWS",
        ),
        (
            "python",
            "#Python",
        ),
        (
            "microsoft",
            "#Microsoft",
        ),
        (
            "apple",
            "#Apple",
        ),
        (
            "meta",
            "#Meta",
        ),
        (
            "startup",
            "#Startups",
        ),
        (
            "software",
            "#Software",
        ),
        (
            "developer",
            "#Developers",
        ),
        (
            "technology",
            "#Technology",
        ),
    ]

    for keyword, hashtag in keyword_map:

        if keyword in text and hashtag not in hashtags:

            hashtags.append(
                hashtag
            )

    # Always keep TechNews for technology/news content
    if "#TechNews" not in hashtags:

        hashtags.append(
            "#TechNews"
        )

    # Maximum 5 hashtags
    return hashtags[:5]


# ==========================================================
# GENERATE LINKEDIN POST
# ==========================================================

def generate_post(
    title: str,
    summary: str,
    source: str,
):
    """
    Generate a polished, article-grounded LinkedIn post.

    Existing API:
        generate_post(
            title,
            summary,
            source
        )

    Returns:
        {
            "prompt": "...",
            "generated_post": "..."
        }
    """

    # ======================================================
    # CLEAN INPUT
    # ======================================================

    clean_title_value = clean_title(
        title
    )

    clean_summary_value = clean_summary(
        summary
    )

    clean_source_value = clean_text(
        source
    )

    # ======================================================
    # BUILD EXISTING PROMPT
    # ======================================================

    prompt = build_linkedin_prompt(
        clean_title_value,
        clean_summary_value,
        clean_source_value,
    )

    # ======================================================
    # ARTICLE CONTENT FALLBACK
    # ======================================================

    if not clean_summary_value:

        clean_summary_value = (
            "The article reports a recent development "
            "in the technology industry."
        )

    # ======================================================
    # TAKEAWAYS
    # ======================================================

    takeaways = build_takeaways(
        clean_title_value,
        clean_summary_value,
    )

    # ======================================================
    # BIGGER PICTURE
    # ======================================================

    bigger_picture = build_bigger_picture(
        clean_title_value,
        clean_summary_value,
    )

    # ======================================================
    # HASHTAGS
    # ======================================================

    hashtags = generate_hashtags(
        clean_title_value,
        clean_summary_value,
    )

    hashtag_text = " ".join(
        hashtags
    )

    # ======================================================
    # BUILD POST
    # ======================================================

    post_parts = []

    # ------------------------------------------------------
    # HOOK
    # ------------------------------------------------------

    post_parts.append(
        f"🚀 {clean_title_value}"
    )

    post_parts.append("")

    # ------------------------------------------------------
    # ARTICLE SUMMARY
    # ------------------------------------------------------

    post_parts.append(
        clean_summary_value
    )

    post_parts.append("")

    # ------------------------------------------------------
    # TAKEAWAYS
    # ------------------------------------------------------

    post_parts.append(
        "💡 Key takeaways:"
    )

    for takeaway in takeaways:

        post_parts.append(
            f"• {takeaway}"
        )

    post_parts.append("")

    # ------------------------------------------------------
    # BIGGER PICTURE
    # ------------------------------------------------------

    post_parts.append(
        "📌 The bigger picture:"
    )

    post_parts.append(
        bigger_picture
    )

    post_parts.append("")

    # ------------------------------------------------------
    # ENGAGEMENT QUESTION
    # ------------------------------------------------------

    post_parts.append(
        "💬 What do you think about this development?"
    )

    post_parts.append(
        "How do you see it affecting users, businesses, "
        "or the technology industry?"
    )

    post_parts.append("")

    # ------------------------------------------------------
    # HASHTAGS
    # ------------------------------------------------------

    post_parts.append(
        hashtag_text
    )

    generated_post = "\n".join(
        post_parts
    ).strip()

    # ======================================================
    # FINAL CLEANUP
    # ======================================================

    generated_post = remove_unsupported_phrases(
        generated_post
    )

    # Remove accidental duplicate blank lines
    generated_post = re.sub(
        r"\n{3,}",
        "\n\n",
        generated_post,
    ).strip()

    # ======================================================
    # RETURN
    # ======================================================

    return {
        "prompt": prompt,
        "generated_post": generated_post,
    }