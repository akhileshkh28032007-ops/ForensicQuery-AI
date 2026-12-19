// ForensicQuery AI

document.addEventListener("DOMContentLoaded", function () {
    loadDocuments();
});


// UPLOAD FILE
async function uploadFile() {

    const fileInput = document.getElementById("fileInput");

    if (!fileInput.files.length) {
        alert("Please select a file.");
        return;
    }

    const formData = new FormData();

    formData.append("file", fileInput.files[0]);

    try {

        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Upload failed");
        }

        alert("Evidence uploaded successfully!");

        fileInput.value = "";

        await loadDocuments();

    } catch (error) {

        console.error(error);

        alert("Upload error: " + error.message);
    }
}


// LOAD DOCUMENTS
async function loadDocuments() {

    const list = document.getElementById("documentList");

    try {

        const response = await fetch("/api/documents");

        const data = await response.json();

        list.innerHTML = "";

        const documents = data.documents || [];

        if (documents.length === 0) {
            list.innerHTML = "<li>No evidence uploaded yet.</li>";
            return;
        }

        documents.forEach(function (doc) {

            const item = document.createElement("li");

            item.textContent =
                "📄 " + doc.filename + " (" +
                doc.file_type.toUpperCase() + ")";

            list.appendChild(item);

        });

    } catch (error) {

        console.error(error);

        list.innerHTML = "<li>Unable to load documents.</li>";
    }
}


// ADD CHAT MESSAGE
function addMessage(message, className) {

    const chatBox = document.getElementById("chatBox");

    const div = document.createElement("div");

    div.className = "message " + className;

    div.textContent = message;

    chatBox.appendChild(div);

    chatBox.scrollTop = chatBox.scrollHeight;

    return div;
}


// GEMINI AI CHAT
async function sendMessage() {

    const input = document.getElementById("question");

    const question = input.value.trim();

    if (!question) {
        alert("Enter your question.");
        return;
    }

    addMessage("You: " + question, "user-message");

    input.value = "";

    const loading = addMessage(
        "Analysing evidence...",
        "ai-message"
    );

    try {

        const response = await fetch("/api/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question
            })

        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "AI request failed");
        }

        loading.textContent = "Gemini AI:\n" + result.answer;

    } catch (error) {

        loading.textContent = "Error: " + error.message;

    }
}


// ENTER KEY SUPPORT
document.addEventListener("DOMContentLoaded", function () {

    const input = document.getElementById("question");

    if (input) {

        input.addEventListener("keypress", function (event) {

            if (event.key === "Enter") {
                sendMessage();
            }

        });

    }

});