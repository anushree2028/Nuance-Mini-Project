const searchInput = document.getElementById("searchInput");
const category = document.getElementById("category");
const searchButton = document.getElementById("searchButton");
const searchStatus = document.getElementById("searchStatus");
const articleResults = document.getElementById("articleResults");

const analysisSection = document.getElementById("analysis");

// Search articles
searchButton.addEventListener("click", searchArticles);

searchInput.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        searchArticles();
    }
});

async function searchArticles() {
    const query = searchInput.value.trim();

    if (query.length < 2) {
        searchStatus.textContent = "Please enter a topic to search.";
        return;
    }

    searchButton.disabled = true;
    searchStatus.textContent = "Searching for articles...";
    articleResults.innerHTML = "";
    analysisSection.hidden = true;

    try {
        const response = await fetch("/api/search", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                query: query,
                category: category.value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Search failed.");
        }

        if (!data.articles || data.articles.length === 0) {
            searchStatus.textContent = "No articles found. Try another topic.";
            return;
        }

        searchStatus.textContent =
            data.articles.length + " articles found.";

        displayArticles(data.articles);

    } catch (error) {
        searchStatus.textContent = error.message;
    } finally {
        searchButton.disabled = false;
    }
}


// Display search results
function displayArticles(articles) {
    articleResults.innerHTML = "";

    articles.forEach(function(article) {
        const card = document.createElement("div");
        card.className = "article-card";

        const title = document.createElement("h3");
        title.textContent = article.title || "Untitled article";

        const description = document.createElement("p");
        description.textContent =
            article.description || "No description available.";

        const source = document.createElement("p");
        source.className = "source";
        source.textContent = "Source: " +
            (article.source || "Website");

        const link = document.createElement("a");
        link.href = article.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Open original article ↗";

        const button = document.createElement("button");
        button.className = "analyse-button";
        button.textContent = "Analyse Article →";

        button.addEventListener("click", function() {
            analyseArticle(article.url, button);
        });

        card.appendChild(title);
        card.appendChild(description);
        card.appendChild(source);
        card.appendChild(link);
        card.appendChild(document.createElement("br"));
        card.appendChild(button);

        articleResults.appendChild(card);
    });
}


// Analyse selected article
async function analyseArticle(url, button) {
    const originalText = button.textContent;

    button.disabled = true;
    button.textContent = "Analysing...";

    searchStatus.textContent = "Extracting and analysing article...";

    try {
        const response = await fetch("/api/analyze-article", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                url: url
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Article analysis failed.");
        }

        showAnalysis(data);

        searchStatus.textContent = "Article analysis completed.";

        analysisSection.hidden = false;
        analysisSection.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {
        searchStatus.textContent = error.message;
    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}


// Display analysis report
function showAnalysis(data) {
    document.getElementById("wordCount").textContent =
        data.word_count;

    document.getElementById("sentenceCount").textContent =
        data.sentence_count;

    document.getElementById("readingTime").textContent =
        data.reading_time;

    displayMatches("emotionalResult", data.emotional_words);
    displayMatches("triggerResult", data.trigger_phrases);
    displayMatches("claimsResult", data.claims);
    displayMatches("positiveResult", data.positive_words);
    displayMatches("negativeResult", data.negative_words);

    document.getElementById("disclaimer").textContent =
        data.disclaimer;
}


// Show detected words and their counts
function displayMatches(elementId, matches) {
    const element = document.getElementById(elementId);

    if (!matches || matches.length === 0) {
        element.textContent = "No matching terms detected.";
        return;
    }

    element.textContent = matches.map(function(item) {
        return item.word + " (" + item.count + ")";
    }).join(", ");
}