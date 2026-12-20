document.addEventListener("DOMContentLoaded", () => {
    console.log("Smart Kisan application loaded successfully.");
});

document.addEventListener("DOMContentLoaded", () => {
    const chatForm = document.querySelector(".ai-chat-form");
    const chatInput = document.getElementById("chatInput");
    const chatMessages = document.getElementById("chatMessages");

    if (chatForm && chatInput && chatMessages) {
        chatForm.addEventListener("submit", async(e) => {
            e.preventDefault();
            const message = chatInput.value.trim();
            if (message) {
                // User's message
                const userMessage = document.createElement("div");
                userMessage.className = "chat-message farmer-message";
                userMessage.innerHTML = `
          <div class="chat-avatar">
            <i class="bi bi-person"></i>
          </div>
          <div class="chat-message-content">
            <strong>You</strong>
            <p>${message}</p>
            <small class="text-muted">${new Date().toLocaleTimeString()}</small>
          </div>
        `;
                chatMessages.appendChild(userMessage);

                // Send message to server
                const formData = new FormData(chatForm);
                const response = await fetch(chatForm.action, {
                    method: "POST",
                    body: formData,
                });

                const data = await response.json();
                const botMessage = document.createElement("div");
                botMessage.className = "chat-message assistant-message";
                botMessage.innerHTML = `
          <div class="chat-avatar">
            <i class="bi bi-robot"></i>
          </div>
          <div class="chat-message-content">
            <strong>Smart Kisan AI</strong>
            <p>${data.reply}</p>
            <small class="text-muted">${new Date().toLocaleTimeString()}</small>
            <button type="button" class="btn btn-sm btn-outline-success speak-answer" data-speak="${data.reply}">
              <i class="bi bi-volume-up"></i> Read answer aloud
            </button>
          </div>
        `;
                chatMessages.appendChild(botMessage);

                chatInput.value = "";
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
        });
    }
});