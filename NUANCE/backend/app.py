from flask import Flask, request, jsonify, send_from_directory
from ddgs import DDGS
import trafilatura
import re
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path=""
)


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


# --------------------------------
# SEARCH ARTICLES
# --------------------------------

@app.route("/api/search", methods=["POST"])
def search_articles():

    data = request.get_json(silent=True) or {}

    query = data.get("query", "").strip()
    category = data.get("category", "all")

    if len(query) < 2:
        return jsonify({"error": "Enter a topic to search."}), 400

    results = []

    try:
        with DDGS() as ddgs:

            if category == "news":
                found = ddgs.news(
                    query,
                    region="in-en",
                    safesearch="moderate",
                    max_results=10
                )
            else:
                found = ddgs.text(
                    query,
                    region="in-en",
                    safesearch="moderate",
                    max_results=10
                )

            for item in found:

                results.append({
                    "title": item.get("title", "Untitled"),
                    "url": item.get("url", ""),
                    "source": item.get(
                        "source",
                        item.get("hostname", "Website")
                    ),
                    "description": item.get("body", "")
                })

        return jsonify({"articles": results})

    except Exception:
        return jsonify({
            "error": "Search is temporarily unavailable. Try again."
        }), 502


# --------------------------------
# WORD AND PHRASE DICTIONARIES
# --------------------------------

EMOTIONAL_WORDS = [
    "shocking", "amazing", "terrible", "wonderful",
    "fear", "danger", "crisis", "horrible", "fantastic",
    "incredible", "devastating", "urgent", "threatening",
    "frightening", "scary", "terrifying", "surprising",
    "outrageous", "disgusting", "beautiful", "exciting",
    "heartbreaking", "unbelievable", "furious", "angry",
    "sad", "happy", "joyful", "hopeful", "desperate",
    "tragic", "alarming", "astonishing", "dramatic",
    "painful", "brilliant", "delightful", "awful",
    "stressful", "worrying", "wonderfully", "fearful",
    "devastated", "thrilling", "annoying", "upsetting"
]

TRIGGER_PHRASES = [
    "act now", "wake up", "before it is too late",
    "before it's too late", "don't miss out",
    "do not miss out", "shocking truth", "share this",
    "spread the word", "you must", "never forget",
    "limited time", "last chance", "what they don't want you to know",
    "everyone needs to know", "open your eyes",
    "don't ignore", "do not ignore", "urgent warning",
    "breaking news", "must see", "click here",
    "protect yourself", "save your future"
]

CLAIM_PHRASES = [
    "according to", "research shows", "study shows",
    "studies show", "experts say", "data shows",
    "report states", "scientists found",
    "evidence suggests", "research suggests",
    "a recent study", "scientific study",
    "official report", "statistics show",
    "according to experts", "research indicates",
    "the study found", "the report found",
    "it has been reported", "sources claim",
    "it is believed", "records show"
]

POSITIVE_WORDS = [
    "success", "successful", "benefit", "benefits",
    "improve", "improved", "improvement", "hope",
    "progress", "excellent", "support", "growth",
    "achievement", "achieve", "happy", "joy",
    "peace", "love", "strong", "helpful",
    "positive", "wonderful", "beautiful", "opportunity",
    "effective", "better", "inspiring", "innovative",
    "valuable", "great", "win", "victory",
    "confidence", "solution", "develop", "prosperity"
]

NEGATIVE_WORDS = [
    "failure", "danger", "crisis", "fear",
    "problem", "threat", "damage", "disaster",
    "terrible", "horrible", "violence", "loss",
    "sad", "angry", "hate", "weak",
    "negative", "difficult", "risk", "warning",
    "harmful", "stress", "anxiety", "conflict",
    "poor", "destroy", "cruel", "unfair",
    "dangerous", "tragic", "worst", "suffer",
    "decline", "crash", "disappointing", "fail"
]


# --------------------------------
# FIND MATCHING WORDS AND PHRASES
# --------------------------------

def find_matches(text, terms):

    matches = []

    for term in terms:

        pattern = (
            r"(?<!\w)"
            + re.escape(term)
            + r"(?!\w)"
        )

        count = len(
            re.findall(pattern, text, re.IGNORECASE)
        )

        if count > 0:

            matches.append({
                "word": term,
                "count": count
            })

    return matches


# --------------------------------
# ANALYSE ARTICLE TEXT
# --------------------------------

def analyse_text(text):

    words = re.findall(r"\b[\w'-]+\b", text)

    sentences = [
        s.strip()
        for s in re.split(r"[.!?]+", text)
        if s.strip()
    ]

    return {

        "word_count": len(words),

        "sentence_count": len(sentences),

        "reading_time": max(
            1,
            round(len(words) / 200)
        ),

        "emotional_words": find_matches(
            text, EMOTIONAL_WORDS
        ),

        "trigger_phrases": find_matches(
            text, TRIGGER_PHRASES
        ),

        "claims": find_matches(
            text, CLAIM_PHRASES
        ),

        "positive_words": find_matches(
            text, POSITIVE_WORDS
        ),

        "negative_words": find_matches(
            text, NEGATIVE_WORDS
        ),

        "disclaimer": (
            "These results identify language patterns only. "
            "They do not prove the author's intention or "
            "whether an article is true or false."
        )
    }


# --------------------------------
# ANALYSE SELECTED ONLINE ARTICLE
# --------------------------------

@app.route("/api/analyze-article", methods=["POST"])
def analyze_article():

    data = request.get_json(silent=True) or {}

    url = data.get("url", "").strip()

    if not re.match(r"^https?://", url, re.IGNORECASE):
        return jsonify({"error": "Invalid article URL."}), 400

    try:

        downloaded = trafilatura.fetch_url(url)

        if not downloaded:
            return jsonify({
                "error": "Could not access this article."
            }), 400

        article_text = trafilatura.extract(downloaded)

        if not article_text or len(article_text) < 50:
            return jsonify({
                "error": "Could not extract enough article text."
            }), 400

        result = analyse_text(article_text)

        return jsonify(result)

    except Exception:
        return jsonify({
            "error": "Article extraction failed. Try another article."
        }), 502


# --------------------------------
# ANALYSE PASTED TEXT (OPTIONAL)
# --------------------------------

@app.route("/api/analyze", methods=["POST"])
def analyze_pasted_text():

    data = request.get_json(silent=True) or {}

    text = data.get("text", "").strip()

    if len(text) < 20:
        return jsonify({
            "error": "Enter at least 20 characters."
        }), 400

    return jsonify(analyse_text(text))


# --------------------------------
# START SERVER
# --------------------------------

if __name__ == "__main__":

    app.run(debug=True)